""" "Bu ay" and "geçen ay" for the spending tools (D-024).

The prompt gives the model the resolved dates, yet it sometimes sent last month's dates of
another year (E3: 4 of 8 one-month questions). So the dates also stand in the tools'
descriptions, and a call with the wrong year is refused: the model gets the right dates and calls
again. The user never sees a number of the wrong year.
"""

import re
from datetime import date, timedelta

from app.ai.tools.base import ToolArgs, ToolArgumentError
from app.core.text import turkish_upper
from app.services.installment_schedule import add_months, first_of_month

PERIOD_TOOLS = ("query_transactions", "aggregate_spending", "compare_periods")
_PERIOD_FIELDS = (("date_from", "date_to"), ("a_from", "a_to"), ("b_from", "b_to"))

# "geçen ay" with its case endings, also typed without Turkish letters; not "geçen aylar" (past
# months) or "geçen ayakkabı".
_LAST_MONTH = re.compile(r"\bGE[ÇC]EN\s+AY(?:A|[Iİ]|[Iİ]N|DA|DAN|LA|K[Iİ]\w*)?\b")
# The user named a year: a period of another year may be exactly what was asked.
_YEAR = re.compile(r"\bY[Iİ]L|\bSENE|\b20\d\d\b")


def month_bounds(day: date) -> tuple[date, date]:
    first = first_of_month(day)
    return first, add_months(first, 1) - timedelta(days=1)


def last_month_bounds(today: date) -> tuple[date, date]:
    return month_bounds(add_months(first_of_month(today), -1))


def periods_note(today: date) -> str:
    """Added to the descriptions of PERIOD_TOOLS."""
    this_from, this_to = month_bounds(today)
    last_from, last_to = last_month_bounds(today)
    return (
        f' Today is {today}. "bu ay" = {this_from} to {this_to}, '
        f'"geçen ay" = {last_from} to {last_to}.'
    )


def asks_last_month(question: str) -> bool:
    text = turkish_upper(question)
    return bool(_LAST_MONTH.search(text)) and not _YEAR.search(text)


def check_last_month(question: str, today: date, args: ToolArgs) -> None:
    """Refuse last month's calendar month of another year when the user said "geçen ay"."""
    if not asks_last_month(question):
        return
    last_from, last_to = last_month_bounds(today)
    for from_field, to_field in _PERIOD_FIELDS:
        start, end = getattr(args, from_field, None), getattr(args, to_field, None)
        if start is None or end is None or first_of_month(start) != first_of_month(end):
            continue
        if start.month == last_from.month and start.year != last_from.year:
            raise ToolArgumentError(
                f'{from_field}/{to_field}: wrong year. "geçen ay" = {last_from} to {last_to}. '
                "Call the tool again with these dates."
            )
