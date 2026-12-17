"""The demo data (scripts/seed_demo.py): three months that look right on every day of the month,
the live part of the demo on top of them, and the accounts the script must not touch."""

from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Observation, Product, Transaction, User
from app.models.base import Base
from app.models.enums import CategoryKey, MatchDecisionStatus, ObservationSource, ObservationStatus
from app.schemas.transactions import (
    ConfirmBatchResponse,
    ManualTransactionRequest,
    TransactionDetail,
)
from app.services.analytics import AnalyticsService, month_end
from app.services.budget_service import BudgetService
from app.services.installment_schedule import add_months, first_of_month
from app.services.product_service import ProductService
from app.services.transaction_service import TransactionService
from app.storage.backend import LocalStorage
from scripts.demo_data import (
    LIVE_BANK,
    LIVE_MEDIAMARKT,
    LIVE_MIGROS,
    SOFA_PAYMENT,
    THIS_MONTH,
    Entry,
    live_day,
)
from scripts.seed_demo import KEPT_TABLES, Seeder, seed
from tests.conftest import make_test_settings

DEMO_DAY = date(2026, 12, 21)
DAYS = [date(2026, 12, 1), DEMO_DAY, date(2027, 1, 31), date(2027, 3, 1), date(2027, 4, 30)]


async def _user(session: AsyncSession, email: str) -> User:
    user = User(email=email, password_hash="not-a-hash")
    session.add(user)
    await session.flush()
    return user


async def _seeded(session: AsyncSession, name: str, today: date) -> User:
    user = await _user(session, f"{name}@example.test")
    await seed(session, user.email, today=today, settings=make_test_settings())
    return user


async def _month_total(session: AsyncSession, user: User, day: date) -> int:
    start = first_of_month(day)
    return await AnalyticsService(session).spending_total(user.id, start, month_end(start))


async def _count(session: AsyncSession, query) -> int:  # noqa: ANN001
    return (await session.execute(query)).scalar_one()


@pytest.mark.parametrize("today", DAYS, ids=str)
async def test_the_home_screen_is_the_same_on_every_day(
    db_session: AsyncSession, today: date
) -> None:
    user = await _seeded(db_session, f"demo-{today}", today)

    assert await _month_total(db_session, user, today) == 26_001_80
    assert await _month_total(db_session, user, add_months(today, -1)) == 39_960_15
    assert await _month_total(db_session, user, add_months(today, -2)) == 12_591_25
    due = await AnalyticsService(db_session).payments_due(user.id, first_of_month(today))
    assert sorted((p.merchant, p.seq, p.count, p.amount_minor) for p in due) == [
        ("Hepsiburada", 3, 6, 1_249_90),
        ("Vatan Bilgisayar", 2, 12, 2_749_90),
    ]
    budgets = await BudgetService(db_session).usage(user.id, first_of_month(today))
    assert {b.category_key: (b.pct, b.state) for b in budgets} == {
        CategoryKey.GROCERY: (90, "WARNING"),
        CategoryKey.TECHNOLOGY: (75, "OK"),
    }
    products = ProductService(db_session, make_test_settings(), today=lambda: today)
    soon = {p.name: p for p in await products.attention(user.id)}
    assert soon['Samsung 55" TV'].return_window.days_left == 2  # type: ignore[union-attr]
    assert soon["AirPods Pro"].warranty.days_left == 20  # type: ignore[union-attr]
    assert len((await products.products(user.id)).items) == 3
    future = select(func.count(Transaction.id)).where(
        Transaction.user_id == user.id, Transaction.purchase_date > today
    )
    assert await _count(db_session, future) == 0


async def test_receipts_and_bank_rows_are_merged_and_nothing_waits(
    db_session: AsyncSession,
) -> None:
    user = await _seeded(db_session, "demo-merges", DEMO_DAY)

    settings = make_test_settings()
    service = TransactionService(db_session, LocalStorage(settings.storage_root), settings)
    merged = await service.list_matches(
        user.id, MatchDecisionStatus.AUTO_ACCEPTED, limit=50, offset=0
    )
    # Starbucks, Kahve Dünyası, Köfteci Yusuf, BİM; and the installment rows 1/6, 2/6, 1/12
    kinds = sorted(m.match_type for m in merged)
    assert kinds == ["DUPLICATE"] * 4 + ["INSTALLMENT"] * 3
    asked = await service.list_matches(user.id, MatchDecisionStatus.PENDING, limit=50, offset=0)
    assert asked == []
    waiting = select(func.count(Observation.id)).where(
        Observation.user_id == user.id, Observation.status != ObservationStatus.CONFIRMED
    )
    assert await _count(db_session, waiting) == 0
    estimated = select(func.count(Transaction.id)).where(
        Transaction.user_id == user.id, Transaction.is_estimated
    )
    assert await _count(db_session, estimated) == 0  # every k/n row found its purchase


@pytest.mark.parametrize("today", DAYS, ids=str)
async def test_the_live_part_of_the_demo(db_session: AsyncSession, today: date) -> None:
    """docs/DEMO.md: the bank screen first, then the same Migros receipt, then MediaMarkt."""
    user = await _seeded(db_session, f"demo-live-{today}", today)
    before = await _month_total(db_session, user, today)
    seeder = Seeder(db_session, make_test_settings(), user.id, today)
    day = live_day(today)
    names = ["Migros", "Hepsiburada", "Starbucks", "BiTaksi"]
    rows = [
        (day, Entry(name, CategoryKey.OTHER, bank=line), line)
        for name, line in zip(names, LIVE_BANK, strict=True)
    ]

    saved = await seeder.bank_screen(rows, today)

    assert isinstance(saved, ConfirmBatchResponse)
    assert [t.merchant_display for t in saved.created] == ["Migros", "Starbucks", "BiTaksi"]
    [sofa] = saved.linked
    assert (sofa.seq, sofa.count) == (3, 6)
    assert sofa.transaction.merchant_display == "Hepsiburada"
    bank_spending = sum(line.minor for line in LIVE_BANK) - SOFA_PAYMENT
    assert await _month_total(db_session, user, today) == before + bank_spending

    migros = await seeder.receipt(
        Entry("Migros", LIVE_MIGROS.category, receipt=LIVE_MIGROS), LIVE_MIGROS, day, today
    )
    assert migros.outcome == "MERGED"
    assert migros.id == saved.created[0].id
    assert await _month_total(db_session, user, today) == before + bank_spending

    media = await seeder.receipt(
        Entry("MediaMarkt", LIVE_MEDIAMARKT.category, receipt=LIVE_MEDIAMARKT),
        LIVE_MEDIAMARKT,
        day,
        today,
    )
    assert isinstance(media, TransactionDetail)
    assert media.outcome == "CREATED"
    assert len(media.product_suggestions) == 1
    budgets = await BudgetService(db_session).usage(user.id, first_of_month(today))
    [technology] = [b for b in budgets if b.category_key == CategoryKey.TECHNOLOGY]
    assert (technology.pct, technology.state) == (93, "WARNING")


async def test_the_fallback_by_hand_still_merges(db_session: AsyncSession) -> None:
    """docs/DEMO.md part 3: the receipt cannot be read, so it is typed in (without the time)."""
    user = await _seeded(db_session, "demo-by-hand", DEMO_DAY)
    settings = make_test_settings()
    seeder = Seeder(db_session, settings, user.id, DEMO_DAY)
    day, line = live_day(DEMO_DAY), LIVE_BANK[0]
    await seeder.bank_screen(
        [(day, Entry("Migros", CategoryKey.GROCERY, bank=line), line)], DEMO_DAY
    )

    service = TransactionService(db_session, LocalStorage(settings.storage_root), settings)
    saved = await service.create_manual(
        user.id,
        ManualTransactionRequest(
            merchant_display="Migros",
            date=day,
            total_minor=LIVE_MIGROS.total,
            category_key=CategoryKey.GROCERY,
        ),
    )

    assert saved.outcome == "MERGED"


async def test_reset_starts_over_and_touches_nobody_else(db_session: AsyncSession) -> None:
    other = await _seeded(db_session, "demo-other", DEMO_DAY)
    user = await _seeded(db_session, "demo-reset", DEMO_DAY)
    settings = make_test_settings()
    tables = [
        t for t in Base.metadata.sorted_tables if "user_id" in t.c and t.name not in KEPT_TABLES
    ]

    async def rows(owner: User) -> dict[str, int]:
        return {
            t.name: await _count(
                db_session, select(func.count()).select_from(t).where(t.c.user_id == owner.id)
            )
            for t in tables
        }

    fresh, others = await rows(user), await rows(other)
    db_session.add(Product(user_id=user.id, name="Left over", status="ACTIVE"))
    await db_session.commit()
    with pytest.raises(SystemExit):
        await seed(db_session, user.email, today=DEMO_DAY, settings=settings)

    await seed(db_session, user.email, reset=True, today=DEMO_DAY, settings=settings)

    assert await rows(user) == fresh
    assert await rows(other) == others
    left = select(func.count(Product.id)).where(
        Product.user_id == user.id, Product.name == "Left over"
    )
    assert await _count(db_session, left) == 0


@pytest.mark.parametrize("reset", [False, True])
@pytest.mark.parametrize("email", ["someone@gmail.com", "real.person@company.com.tr"])
async def test_a_real_looking_account_is_refused(
    db_session: AsyncSession, email: str, reset: bool
) -> None:
    user = await _user(db_session, email)
    db_session.add(Product(user_id=user.id, name="Mine", status="ACTIVE"))
    await db_session.flush()
    with pytest.raises(SystemExit):
        await seed(db_session, email, reset=reset, settings=make_test_settings())
    mine = select(func.count(Product.id)).where(Product.user_id == user.id)
    assert await _count(db_session, mine) == 1


def test_the_story_has_every_source() -> None:
    kinds = {(e.receipt is not None, e.bank is not None) for e in THIS_MONTH}
    assert kinds == {(True, False), (False, True), (True, True), (False, False)}
    assert ObservationSource.MANUAL  # typed by hand = neither of the two
