"""get_upcoming_deadlines: the deadlines the P13 reminders are computed from."""

from fastapi import FastAPI
from httpx import AsyncClient

from app.ai.tools.deadlines import GET_UPCOMING_DEADLINES, UpcomingDeadlinesArgs
from app.services.installment_schedule import add_months, default_first_due_month
from tests.assistant_helpers import build_world, buy, data, month_start, today


async def test_warranty_return_and_last_installment(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    world = await build_world(api_client)

    out = await data(api_app, world.a, "get_upcoming_deadlines", {"days": 365})

    kinds = [(d["type"], d.get("days_left")) for d in out["deadlines"]]
    assert ("RETURN", 2) in kinds
    assert ("WARRANTY", 20) in kinds
    last = add_months(default_first_due_month(month_start()), 5)
    installment = next(d for d in out["deadlines"] if d["type"] == "INSTALLMENT_END")
    assert installment["month"] == f"{last.year:04d}-{last.month:02d}"
    assert installment["merchant"] == "MediaMarkt"
    assert out["deadlines"] == sorted(out["deadlines"], key=lambda d: (d["date"], d["type"]))


async def test_types_and_days_filter(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)

    warranties = await data(
        api_app, world.a, "get_upcoming_deadlines", {"days": 60, "types": ["WARRANTY"]}
    )
    soon = await data(api_app, world.a, "get_upcoming_deadlines", {"days": 5})

    assert [(d["type"], d["product"]) for d in warranties["deadlines"]] == [
        ("WARRANTY", "AirPods Pro")
    ]
    assert [d["type"] for d in soon["deadlines"]] == ["RETURN"]


async def test_days_are_clamped(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)

    out = await data(api_app, world.a, "get_upcoming_deadlines", {"days": 5000})

    assert out["days"] == 365
    assert out["today"] == today().isoformat()


async def test_installment_ends_without_days_are_not_cut_off(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    """D-026: "Zara taksitlerim ne zaman bitecek?" got the 30-day default, found nothing and was
    answered with "no record". A plan can end up to three years ahead."""
    world = await build_world(api_client)
    await buy(
        api_client, world.a, "Zara", 2_400_000, month_start(), "CLOTHING", installment_count=24
    )
    args = {"types": ["INSTALLMENT_END"]}

    out = await data(api_app, world.a, "get_upcoming_deadlines", args)

    first = default_first_due_month(month_start())
    ends = {d["merchant"]: d["month"] for d in out["deadlines"]}
    assert ends == {
        "MediaMarkt": f"{add_months(first, 5):%Y-%m}",
        "Zara": f"{add_months(first, 23):%Y-%m}",
    }
    assert out["until"] is None and out["days"] is None
    summary = GET_UPCOMING_DEADLINES.summary(UpcomingDeadlinesArgs(**args), out)
    assert summary.startswith("Taksitlerinin bitişi:")
    assert "None" not in summary


async def test_the_other_deadlines_keep_the_30_day_default(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    world = await build_world(api_client)

    everything = await data(api_app, world.a, "get_upcoming_deadlines", {})
    mixed = await data(
        api_app, world.a, "get_upcoming_deadlines", {"types": ["WARRANTY", "INSTALLMENT_END"]}
    )
    asked = await data(
        api_app, world.a, "get_upcoming_deadlines", {"types": ["INSTALLMENT_END"], "days": 7}
    )

    assert [d["type"] for d in everything["deadlines"]] == ["RETURN", "WARRANTY"]
    assert everything["days"] == mixed["days"] == 30
    assert asked["days"] == 7 and asked["deadlines"] == []


async def test_no_installment_plan_says_so(api_app: FastAPI, api_client: AsyncClient) -> None:
    world = await build_world(api_client)
    args = {"types": ["INSTALLMENT_END"]}

    out = await data(api_app, world.b, "get_upcoming_deadlines", args)

    assert out["count"] == 0
    summary = GET_UPCOMING_DEADLINES.summary(UpcomingDeadlinesArgs(**args), out)
    assert summary == "Devam eden bir taksitin yok."
