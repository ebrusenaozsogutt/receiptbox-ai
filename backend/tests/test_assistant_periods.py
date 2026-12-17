""" "Geçen ay" (D-024): the model sometimes sent last month's dates of another year. The resolved
dates stand in the tool descriptions, and a call with the wrong year is sent back to the model."""

from datetime import date

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.ai.tools.base import ToolArgumentError
from app.ai.tools.periods import check_last_month
from app.ai.tools.spending import (
    AggregateSpendingArgs,
    ComparePeriodsArgs,
    QueryTransactionsArgs,
)
from app.services.assistant_service import tool_specs
from app.services.installment_schedule import add_months
from tests.assistant_helpers import ask, build_world, fake, last_month, month_end

TODAY = date(2026, 11, 26)


def spending(date_from: str, date_to: str) -> AggregateSpendingArgs:
    return AggregateSpendingArgs(date_from=date_from, date_to=date_to)


@pytest.mark.parametrize(
    "question",
    [
        "Geçen ay akaryakıta ne kadar harcadım?",
        "GEÇEN AY ne kadar harcadım?",
        "gecen ay ne kadar harcadim",
        "Geçen ayki market harcamam?",
        "Geçen ayın toplamı ne?",
        "Bu ay geçen aya göre daha mı çok harcadım?",
        "Bu ay geçen aydan fazla mı harcadım?",
    ],
)
def test_last_month_of_another_year_is_refused(question: str) -> None:
    with pytest.raises(ToolArgumentError, match="2026-10-01 to 2026-10-31"):
        check_last_month(question, TODAY, spending("2025-10-01", "2025-10-31"))


@pytest.mark.parametrize(
    "question",
    [
        "2025 Ekim ayında ne kadar harcadım?",  # the user named the year
        "Geçen ayı geçen yılın aynı ayıyla karşılaştır",
        "Geçen ay 2025'teki ekimden fazla mı harcadım?",
        "Geçen aylarda ne kadar harcadım?",  # "past months", not last month
        "Geçen ayakkabı alışverişim ne kadardı?",
        "Bu ay ne kadar harcadım?",
    ],
)
def test_other_questions_are_not_touched(question: str) -> None:
    check_last_month(question, TODAY, spending("2025-10-01", "2025-10-31"))


@pytest.mark.parametrize(
    ("date_from", "date_to"),
    [
        ("2026-10-01", "2026-10-31"),  # right
        ("2025-09-01", "2025-09-30"),  # another month: not this mistake
        ("2025-10-01", "2026-10-31"),  # a longer period
    ],
)
def test_other_periods_are_not_touched(date_from: str, date_to: str) -> None:
    check_last_month("Geçen ay ne kadar harcadım?", TODAY, spending(date_from, date_to))


def test_in_january_last_month_is_december_of_the_year_before() -> None:
    today = date(2027, 1, 5)
    question = "Geçen ay ne kadar harcadım?"

    check_last_month(question, today, spending("2026-12-01", "2026-12-31"))
    for year in (2025, 2027):
        with pytest.raises(ToolArgumentError, match="2026-12-01 to 2026-12-31"):
            check_last_month(question, today, spending(f"{year}-12-01", f"{year}-12-31"))


def test_both_periods_of_a_comparison_and_the_purchase_list_are_checked() -> None:
    question = "Bu ay geçen aya göre daha mı çok harcadım?"
    wrong = {"b_from": "2025-10-01", "b_to": "2025-10-31"}

    with pytest.raises(ToolArgumentError):
        check_last_month(
            question, TODAY, ComparePeriodsArgs(a_from="2026-11-01", a_to="2026-11-30", **wrong)
        )
    with pytest.raises(ToolArgumentError):
        check_last_month(
            question, TODAY, QueryTransactionsArgs(date_from="2025-10-01", date_to="2025-10-31")
        )
    check_last_month(question, TODAY, QueryTransactionsArgs())


def test_the_period_tools_carry_the_resolved_dates() -> None:
    described = {t.name: t.description for t in tool_specs(TODAY)}

    for name in ("aggregate_spending", "compare_periods", "query_transactions"):
        assert '"geçen ay" = 2026-10-01 to 2026-10-31' in described[name]
        assert '"bu ay" = 2026-11-01 to 2026-11-30' in described[name]
    assert "geçen ay" not in described["search_products"]


async def test_a_wrong_year_goes_back_to_the_model_and_the_right_month_is_answered(
    api_app: FastAPI, api_client: AsyncClient
) -> None:
    world = await build_world(api_client)
    provider = fake(api_app)
    year_before = add_months(last_month(), -12)
    provider.script_assistant(
        {
            "tool": "aggregate_spending",
            "args": {
                "date_from": year_before.isoformat(),
                "date_to": month_end(year_before).isoformat(),
            },
        },
        {
            "tool": "aggregate_spending",
            "args": {
                "date_from": last_month().isoformat(),
                "date_to": month_end(last_month()).isoformat(),
            },
        },
        {"answer": "Geçen ay toplam 1.000,00 TL harcadın."},
    )

    body = (await ask(api_client, world.a, "Geçen ay ne kadar harcadım?")).json()

    first, second = provider.assistant_tool_outputs[0]
    assert last_month().isoformat() in first["error"]
    assert second["data"]["total"] == "1.000,00 TL"
    assert body["answer"] == "Geçen ay toplam 1.000,00 TL harcadın."
    assert [a["params"]["from"] for a in body["actions"]] == [last_month().isoformat()]
