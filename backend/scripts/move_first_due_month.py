"""One-off (P-127, 2026-12-15): move installment plans made with the old default first month.

    uv run python -m scripts.move_first_due_month            # dry run: prints, changes nothing
    uv run python -m scripts.move_first_due_month --apply    # moves them, in one transaction

The default first installment month was the month after the purchase (P-117); it is now the
purchase month. A plan is moved when its first month is exactly the purchase month + 1 and no bank
row is linked to any of its payments (a plan with bank rows follows the rows and is not touched).
Payment amounts and statuses stay; the INSTALLMENT_END reminders are recomputed. A plan whose
"next month" was chosen by the user looks the same and is moved too (the choice was not stored).

Back up the database first (README 3.1). The output has ids and months only, no names or amounts.
The database is DATABASE_URL (default: the docker compose database on 127.0.0.1:5433).
"""

import argparse
import asyncio
import os
import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models import Observation, Transaction
from app.models.installment import InstallmentPayment, InstallmentPlan
from app.services.installment_schedule import add_months, first_of_month
from app.services.installment_service import InstallmentService
from app.services.reminder_service import ReminderService

DEFAULT_DATABASE_URL = "postgresql+asyncpg://receiptbox:receiptbox@127.0.0.1:5433/receiptbox"


@dataclass(frozen=True)
class Move:
    user_id: uuid.UUID
    plan_id: uuid.UUID
    status: str
    count: int
    old: date
    new: date


async def find_moves(session: AsyncSession) -> tuple[list[Move], list[uuid.UUID]]:
    """The plans to move, and the ids skipped because a bank row is linked to them."""
    linked = set(
        (
            await session.execute(
                select(InstallmentPayment.plan_id)
                .join(Observation, Observation.installment_payment_id == InstallmentPayment.id)
                .distinct()
            )
        ).scalars()
    )
    rows = await session.execute(
        select(InstallmentPlan, Transaction.user_id, Transaction.purchase_date)
        .join(Transaction, Transaction.id == InstallmentPlan.transaction_id)
        .order_by(Transaction.purchase_date, InstallmentPlan.id)
    )
    moves: list[Move] = []
    skipped: list[uuid.UUID] = []
    for plan, user_id, purchase_date in rows:
        new = first_of_month(purchase_date)
        if plan.first_due_month != add_months(new, 1):
            continue
        if plan.id in linked:
            skipped.append(plan.id)
            continue
        moves.append(
            Move(user_id, plan.id, str(plan.status), plan.count, plan.first_due_month, new)
        )
    return moves, skipped


async def apply_moves(session: AsyncSession, moves: list[Move]) -> None:
    """Does not commit."""
    service = InstallmentService(session)
    for move in moves:
        await service.patch_plan(
            move.user_id,
            move.plan_id,
            status=None,
            first_due_month=move.new,
            total_payable_minor=None,
            sent={"first_due_month"},
        )
    for user_id in {move.user_id for move in moves}:
        await ReminderService(session).sync(user_id)


async def run(database_url: str, apply: bool) -> int:
    engine = create_async_engine(database_url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            moves, skipped = await find_moves(session)
            for m in moves:
                print(f"{m.plan_id} {m.status:9} n={m.count:<2} {m.old:%Y-%m} -> {m.new:%Y-%m}")
            for plan_id in skipped:
                print(f"{plan_id} not moved: bank rows are linked")
            if apply:
                await apply_moves(session, moves)
                await session.commit()
            print(f"{'moved' if apply else 'would move'}: {len(moves)}, skipped: {len(skipped)}")
    finally:
        await engine.dispose()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true", help="write the changes")
    args = parser.parse_args()
    return asyncio.run(run(os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL), args.apply))


if __name__ == "__main__":
    raise SystemExit(main())
