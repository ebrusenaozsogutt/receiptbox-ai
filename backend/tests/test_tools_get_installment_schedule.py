"""get_installment_schedule: the P10 schedule and what is still to pay."""

from datetime import date

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text

from app.ai.tools.base import month_tr
from app.ai.tools.deadlines import GET_INSTALLMENT_SCHEDULE, InstallmentScheduleArgs
from app.services.installment_schedule import add_months, default_first_due_month
from tests.assistant_helpers import build_world, data, month_start, run_tool


def key(month: date) -> str:
    return f"{month.year:04d}-{month.month:02d}"


async def test_months_and_remaining_total(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)

    out = await data(
        api_app,
        world.a,
        "get_installment_schedule",
        {"month_from": key(month_start()), "month_to": key(add_months(month_start(), 11))},
    )

    assert out["remaining_total_from_this_month"] == "30.000,00 TL"
    assert len(out["months"]) == 6
    first = out["months"][0]
    assert first["total"] == "5.000,00 TL"
    assert first["payments"][0]["installment"] == "1/6"
    assert first["payments"][0]["status"] == "bekleniyor"


async def test_a_paid_installment_is_named_in_the_note(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    """R-004: the list shows the paid one, the remaining total leaves it out; the note says so."""
    world = await build_world(api_client)
    first_due = default_first_due_month(month_start())
    args = {"month_from": key(month_start()), "month_to": key(add_months(month_start(), 11))}

    before = await data(api_app, world.a, "get_installment_schedule", args)
    async with api_app.state.session_factory() as session:
        await session.execute(
            text(
                "UPDATE installment_payments SET status = 'OBSERVED' WHERE seq = 1 AND plan_id IN "
                "(SELECT id FROM installment_plans WHERE transaction_id = :t)"
            ),
            {"t": world.mediamarkt_id},
        )
        await session.commit()
    after = await data(api_app, world.a, "get_installment_schedule", args)

    assert before["paid_note"] is None
    assert after["remaining_total_from_this_month"] == "25.000,00 TL"
    assert after["paid_note"] == (
        "Ödenen taksitler kalan toplama dahil değil: "
        f"MediaMarkt 1/6 ({month_tr(first_due)}, 5.000,00 TL)."
    )
    summary = GET_INSTALLMENT_SCHEDULE.summary(InstallmentScheduleArgs(**args), after)
    assert after["paid_note"] in summary


async def test_payments_of_past_months_are_not_in_the_note(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    world = await build_world(api_client)
    await api_client.post(
        "/api/v1/transactions",
        json={
            "merchant_display": "Koçtaş",
            "total_minor": 600_000,
            "date": add_months(month_start(), -3).isoformat(),
            "category_key": "HOME",
            "installment_count": 3,
        },
        headers=world.a.headers,
    )

    out = await data(
        api_app,
        world.a,
        "get_installment_schedule",
        {
            "month_from": key(add_months(month_start(), -3)),
            "month_to": key(add_months(month_start(), -1)),
        },
    )

    assert out["months"]
    assert out["paid_note"] is None


async def test_the_range_is_clamped_to_24_months(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)

    out = await data(
        api_app,
        world.a,
        "get_installment_schedule",
        {"month_from": key(month_start()), "month_to": "2099-12"},
    )

    assert out["month_to"] == key(add_months(month_start(), 23))


async def test_bad_months(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)

    reversed_months = await run_tool(
        api_app,
        world.a,
        "get_installment_schedule",
        {"month_from": "2027-05", "month_to": "2027-01"},
    )
    garbage = await run_tool(
        api_app,
        world.a,
        "get_installment_schedule",
        {"month_from": "Kasım", "month_to": "2027-01"},
    )

    assert "error" in reversed_months
    assert "error" in garbage
