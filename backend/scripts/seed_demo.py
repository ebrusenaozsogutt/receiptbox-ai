"""Development only: fill a demo account with three months of made-up purchases (P16).

    uv run python -m scripts.seed_demo --email demo-xyz@example.com           # an empty account
    uv run python -m scripts.seed_demo --email demo-xyz@example.com --reset   # start over

The account must exist already (register it in the app) and must be a demo account: the e-mail has
to end with @example.com or @example.test. Without --reset it must have no purchases. --reset
deletes everything the account contains (purchases, receipts, products, budgets, chat) and seeds
it again; the password, the login on the phone and the AI consent stay.

The story is in demo_data.py. It goes through the same services as the app (with the fixture
provider, so no AI call is made): receipts and bank rows are really read, matched and merged, and
the installment rows really join their plans. Dates are relative to today.

The database is DATABASE_URL (default: the docker compose database on 127.0.0.1:5433).
"""

import argparse
import asyncio
import os
import sys
import uuid
from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai.providers.fake import FakeProvider
from app.ai.schemas import RawBankExtraction, RawBankRow, RawReceiptExtraction, RawReceiptItem
from app.core.config import Settings, get_settings
from app.models import Transaction, User
from app.models.base import Base
from app.models.enums import CategoryKey, ReturnWindowSource, WarrantySource
from app.schemas.products import ProductIn, ReturnWindowIn, WarrantyIn
from app.schemas.transactions import (
    BatchEdit,
    ConfirmBatchRequest,
    ConfirmBatchResponse,
    ConfirmRequest,
    ItemIn,
    ManualTransactionRequest,
    TransactionDetail,
)
from app.services.bank_service import BankService
from app.services.budget_service import BudgetService
from app.services.extraction_service import ExtractionService, business_today
from app.services.installment_schedule import add_months, first_of_month
from app.services.product_defaults import default_warranty_end
from app.services.product_service import ProductService
from app.services.transaction_service import TransactionService
from app.storage.backend import LocalStorage
from scripts.demo_data import (
    AIRPODS,
    AIRPODS_WARRANTY_LEFT,
    GROCERY_BUDGET,
    LAPTOP,
    LAST_MONTH,
    TECHNOLOGY_BUDGET,
    THIS_MONTH,
    TV,
    TV_RETURN_LEFT,
    TWO_MONTHS_AGO,
    BankLine,
    Entry,
    Receipt,
    bank_date,
    bank_lines,
    day_of_this_month,
    money,
    month_day,
)

DEFAULT_DATABASE_URL = "postgresql+asyncpg://receiptbox:receiptbox@127.0.0.1:5433/receiptbox"
DEMO_DOMAINS = ("@example.com", "@example.test")
# --reset keeps the login on the phone.
KEPT_TABLES = {"users", "refresh_tokens"}


def as_text(lines: list[str]) -> str:
    return "\n".join(line.replace("\t", "   ") for line in lines)


def read_receipt(receipt: Receipt, day: date) -> RawReceiptExtraction:
    """What the AI copies from this receipt."""
    return RawReceiptExtraction(
        merchant_raw=receipt.merchant_raw,
        date=f"{day:%d.%m.%Y}",
        time=f"{receipt.at:%H:%M}",
        total=money(receipt.total),
        payment_method="CARD",
        installment_count=None,
        items=[
            RawReceiptItem(name_raw=name, quantity=None, unit_price=None, total_price=money(price))
            for name, price in receipt.items
        ],
    )


def read_bank_row(day: date, row: BankLine) -> RawBankRow:
    return RawBankRow(
        merchant_raw=row.merchant_raw,
        amount_text=f"-{money(row.minor)} TL",
        date_text=bank_date(day),
        time=f"{row.at:%H:%M}" if row.at else None,
        installment_text=row.installment_text,
        is_pending=False,
    )


class Seeder:
    """Writes the story for one user, the way the app would."""

    def __init__(
        self, session: AsyncSession, settings: Settings, user_id: uuid.UUID, today: date
    ) -> None:
        self._user_id = user_id
        self._today = today
        self._provider = FakeProvider()
        self._extraction = ExtractionService(session, self._provider, today=today)
        self._bank = BankService(session, self._provider, settings)
        # The seed stores no files; the storage is only used when a purchase is deleted.
        self._purchases = TransactionService(session, LocalStorage(settings.storage_root), settings)
        self._products = ProductService(session, settings, today=lambda: today)
        self._budgets = BudgetService(session)

    async def run(self) -> None:
        await self._budgets.put(self._user_id, CategoryKey.GROCERY, GROCERY_BUDGET)
        await self._budgets.put(self._user_id, CategoryKey.TECHNOLOGY, TECHNOLOGY_BUDGET)
        airpods = await self._manual(
            AIRPODS, add_months(self._today, -24) + timedelta(days=AIRPODS_WARRANTY_LEFT)
        )
        await self._product(airpods, "AirPods Pro", confirmed=True)
        for months_before, month in ((2, TWO_MONTHS_AGO), (1, LAST_MONTH)):
            days = [(month_day(self._today, months_before, day), entry) for day, entry in month]
            end = first_of_month(add_months(self._today, 1 - months_before)) - timedelta(days=1)
            await self._month(days, capture_date=end)
        count = len(THIS_MONTH)
        await self._month(
            [(day_of_this_month(i, count, self._today), e) for i, e in enumerate(THIS_MONTH)],
            capture_date=self._today,
        )

    async def _month(self, days: list[tuple[date, Entry]], *, capture_date: date) -> None:
        """First what was scanned or typed, then one screenshot of the month's card rows."""
        for day, entry in days:
            if entry.receipt is not None:
                purchase = await self.receipt(entry, entry.receipt, day, capture_date)
                if entry is TV:
                    await self._tv(purchase)
            elif entry.bank is None:
                purchase = await self._manual(entry, day)
                if entry is LAPTOP:
                    await self._product(purchase, "Dizüstü bilgisayar", confirmed=True)
        await self.bank_screen(
            [(day, entry, entry.bank) for day, entry in days if entry.bank is not None],
            capture_date,
        )

    async def receipt(
        self, entry: Entry, receipt: Receipt, day: date, capture_date: date
    ) -> TransactionDetail:
        """Read one receipt and save it, like the review screen."""
        text = as_text(receipt.lines(day))
        self._provider.add(text, read_receipt(receipt, day))
        self._provider.add_category(receipt.merchant_raw, entry.category)
        read = await self._extraction.extract_receipt(
            self._user_id, masked_text=text, capture_date=capture_date, source="CAMERA"
        )
        return _purchase(
            await self._purchases.confirm(
                self._user_id,
                read.observation_id,
                ConfirmRequest(
                    merchant_display=entry.merchant,
                    date=day,
                    time=receipt.at,
                    total_minor=receipt.total,
                    category_key=entry.category,
                    channel=receipt.channel,
                    items=[
                        ItemIn(name_raw=name, total_price_minor=price)
                        for name, price in receipt.items
                    ],
                ),
            )
        )

    async def bank_screen(
        self, rows: list[tuple[date, Entry, BankLine]], capture_date: date
    ) -> ConfirmBatchResponse:
        text = as_text(bank_lines([(day, line) for day, _, line in rows]))
        self._provider.add_bank(
            text, RawBankExtraction(rows=[read_bank_row(day, line) for day, _, line in rows])
        )
        read = await self._bank.extract(
            self._user_id, masked_text=text, bank_hint=None, capture_date=capture_date
        )
        if len(read.rows) != len(rows):
            raise SystemExit("The demo bank screen was not read completely.")
        edits = {
            row.observation_id: BatchEdit(
                merchant_display=entry.merchant, category_key=entry.category
            )
            for row, (_, entry, line) in zip(read.rows, rows, strict=True)
            if line.installment is None
        }
        saved = await self._purchases.confirm_batch(
            self._user_id,
            ConfirmBatchRequest(ids=[row.observation_id for row in read.rows], edits=edits),
        )
        if saved.suggested or saved.skipped:
            reasons = [row.reason for row in saved.skipped] + [
                f"looks like {m.transaction.merchant_display if m.transaction else '?'}"
                for m in saved.suggested
            ]
            raise SystemExit(f"A demo bank row was not saved: {', '.join(reasons)}.")
        return saved

    async def _manual(self, entry: Entry, day: date) -> TransactionDetail:
        return _purchase(
            await self._purchases.create_manual(
                self._user_id,
                ManualTransactionRequest(
                    merchant_display=entry.merchant,
                    date=day,
                    total_minor=entry.total,
                    category_key=entry.category,
                    channel=entry.channel,
                    installment_count=entry.installments,
                ),
            )
        )

    async def _product(
        self, purchase: TransactionDetail, name: str, *, confirmed: bool
    ) -> uuid.UUID:
        product = await self._products.create(
            self._user_id, ProductIn(transaction_id=purchase.id, name=name)
        )
        if confirmed:
            await self._products.put_warranty(
                self._user_id,
                product.id,
                WarrantyIn(
                    end_date=default_warranty_end(purchase.purchase_date),
                    source=WarrantySource.LEGAL_DEFAULT,
                ),
            )
        return product.id

    async def _tv(self, purchase: TransactionDetail) -> None:
        product_id = await self._product(purchase, 'Samsung 55" TV', confirmed=False)
        await self._products.put_return_window(
            self._user_id,
            product_id,
            ReturnWindowIn(
                end_date=self._today + timedelta(days=TV_RETURN_LEFT),
                source=ReturnWindowSource.STORE_POLICY,
            ),
        )


def _purchase(saved: object) -> TransactionDetail:
    if not isinstance(saved, TransactionDetail):
        raise SystemExit("A demo purchase was not saved: it looks like another one.")
    return saved


async def wipe(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Everything the account contains, not the account. Files of scanned receipts stay on the
    disk until `python -m app.maintenance.orphan_files --apply`."""
    for table in reversed(Base.metadata.sorted_tables):
        if "user_id" in table.c and table.name not in KEPT_TABLES:
            await session.execute(delete(table).where(table.c.user_id == user_id))


async def seed(
    session: AsyncSession,
    email: str,
    *,
    reset: bool = False,
    today: date | None = None,
    settings: Settings | None = None,
) -> str:
    if not email.lower().endswith(DEMO_DOMAINS):
        raise SystemExit("Refused: only demo accounts (@example.com / @example.test).")
    user_id = (
        await session.execute(select(User.id).where(User.email == email.lower()))
    ).scalar_one_or_none()
    if user_id is None:
        raise SystemExit("No such account: register it first.")
    purchases = select(func.count(Transaction.id)).where(Transaction.user_id == user_id)
    if reset:
        await wipe(session, user_id)
    elif (await session.execute(purchases)).scalar_one():
        raise SystemExit("Refused: the account already has purchases. Use --reset to start over.")
    await Seeder(session, settings or get_settings(), user_id, today or business_today()).run()
    count = (await session.execute(purchases)).scalar_one()
    return f"Seeded {count} purchases."


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--reset", action="store_true", help="delete the demo data first")
    args = parser.parse_args()
    engine = create_async_engine(os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            print(await seed(session, args.email, reset=args.reset))  # noqa: T201
    finally:
        await engine.dispose()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
