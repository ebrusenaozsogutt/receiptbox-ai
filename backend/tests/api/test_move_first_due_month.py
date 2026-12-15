"""The one-off script that moves plans made with the old default first month (P-127)."""

from datetime import date

from fastapi import FastAPI
from httpx import AsyncClient

from scripts.move_first_due_month import apply_moves, find_moves
from tests.api.test_installments import bank_row, detail, manual, save_rows, slip
from tests.p07_helpers import new_account


async def test_only_plans_one_month_late_without_bank_rows_are_moved(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    user = await new_account(api_client)
    late = await manual(api_client, user, installment_count=3, first_due_month="2026-12-01")
    right = await manual(api_client, user, total=80_000, installment_count=3)
    farther = await manual(
        api_client, user, total=70_000, installment_count=3, first_due_month="2027-01-01"
    )
    linked = (await slip(api_client, api_app, user))["detail"]
    await save_rows(
        api_client,
        user,
        [await bank_row(api_app, user, 1, 6, date(2026, 11, 14), date(2026, 11, 20))],
    )
    moved_plan = await api_client.patch(
        f"/api/v1/installment-plans/{linked['plan']['id']}",
        json={"first_due_month": "2026-12-01"},
        headers=user.headers,
    )
    assert moved_plan.status_code == 200, moved_plan.text

    async with api_app.state.session_factory() as session:
        moves, skipped = await find_moves(session)
        mine = [m for m in moves if str(m.user_id) == str(user.user_id)]
        assert [str(m.plan_id) for m in mine] == [late["plan"]["id"]]
        assert linked["plan"]["id"] in {str(i) for i in skipped}
        await apply_moves(session, mine)
        await session.commit()
        again, _ = await find_moves(session)
        assert late["plan"]["id"] not in {str(m.plan_id) for m in again}  # running twice is safe

    plan = (await detail(api_client, user, late["id"]))["plan"]
    assert [p["due_month"] for p in plan["payments"]] == ["2026-11-01", "2026-12-01", "2027-01-01"]
    assert [p["amount_minor"] for p in plan["payments"]] == [30_000] * 3
    for other, first in ((right, "2026-11-01"), (farther, "2027-01-01"), (linked, "2026-12-01")):
        assert (await detail(api_client, user, other["id"]))["plan"]["first_due_month"] == first
