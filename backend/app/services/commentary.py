"""The optional AI commentary on a spending comparison (spec 11.2, P11).

Privacy and correctness rules, each enforced here (and tested):
- The model receives ONLY the computed aggregates of `CompareOut`: two period totals, the
  difference, the change in percent and up to three categories with their two amounts. Never a
  transaction, a shop, an item, a date of a purchase or a user id (`build_facts`).
- The LLM never produces a number shown as a fact: every number in the answer must be one of the
  numbers written in the facts, character for character, or the answer is dropped
  (`accept_answer`). At most two sentences are kept.
- No consent, no provider, a provider error or a rejected answer -> no commentary (null). The
  screen then simply shows nothing.
- Answers are cached per user and per facts text (which contains the two periods), so the same
  comparison does not call the model again; the cache lives in the process (no Redis, D-008).
"""

import hashlib
import logging
import re
import time
import uuid
from collections import OrderedDict
from collections.abc import Callable
from datetime import date, timedelta

from app.ai.provider import AIProvider, ProviderError
from app.core.money import format_minor
from app.schemas.analytics import CompareOut

logger = logging.getLogger("receiptbox.commentary")

MAX_SENTENCES = 2
MAX_CHARS = 320
CACHE_TTL_SECONDS = 6 * 60 * 60
CACHE_SIZE = 1000

_MONTHS_TR = (
    "Ocak",
    "Şubat",
    "Mart",
    "Nisan",
    "Mayıs",
    "Haziran",
    "Temmuz",
    "Ağustos",
    "Eylül",
    "Ekim",
    "Kasım",
    "Aralık",
)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def money(minor: int) -> str:
    return f"{format_minor(minor)} TL"


def percent(value: float) -> str:
    return "%" + f"{value:.1f}".replace(".", ",")


def _day(d: date) -> str:
    return f"{d.day} {_MONTHS_TR[d.month - 1]} {d.year}"


def period_name(first: date, last: date) -> str:
    """How a period is called in a sentence: "Aralık 2026", "2026 yılı", else its two days."""
    if first.day == 1 and (last + timedelta(days=1)).day == 1:
        if (first.year, first.month) == (last.year, last.month):
            return f"{_MONTHS_TR[first.month - 1]} {first.year}"
        if (first.month, last.month) == (1, 12) and first.year == last.year:
            return f"{first.year} yılı"
    return f"{_day(first)} - {_day(last)}"


def change_words(delta_minor: int) -> str:
    """The difference without a sign, with its direction in words."""
    if delta_minor == 0:
        return "değişim yok"
    direction = "artış" if delta_minor > 0 else "azalış"
    return f"{money(abs(delta_minor))} {direction}"


# A change in percent is only told when it means something (owner report 2026-12-13, P-122):
# against a previous period of 300 TL, "+%8117" says nothing the TL difference does not.
MIN_PREVIOUS_FOR_PCT_MINOR = 10_000  # 100,00 TL
MAX_SHOWN_PCT = 200.0  # more than three times as much: only the TL difference


def shown_pct(delta_pct: float | None, previous_minor: int) -> float | None:
    """The percentage to show, or None when it is meaningless (same rule as the app)."""
    if delta_pct is None or previous_minor < MIN_PREVIOUS_FOR_PCT_MINOR:
        return None
    return delta_pct if abs(delta_pct) <= MAX_SHOWN_PCT else None


def build_facts(result: CompareOut) -> str:
    """The whole input of the model: computed numbers and category names, nothing else. The
    periods carry their names and differences have no sign (real-data finding 2026-12-12: with
    "Dönem A / B" and "-7.892,72 TL" the model wrote "Dönem B'ye göre -7.892,72 TL azalarak")."""
    lines = [
        f"Bu dönem: {period_name(result.a.date_from, result.a.date_to)}, "
        f"toplam harcama {money(result.a.total_minor)}",
        f"Önceki dönem: {period_name(result.b.date_from, result.b.date_to)}, "
        f"toplam harcama {money(result.b.total_minor)}",
        f"Toplam değişim: {change_words(result.delta_minor)}",
    ]
    if result.delta_pct is not None:
        lines.append(f"Değişim oranı: {percent(abs(result.delta_pct))}")
    for change in result.top_categories:
        lines.append(
            f"Kategori {change.label}: bu dönem {money(change.a_minor)}, "
            f"önceki dönem {money(change.b_minor)}, {change_words(change.delta_minor)}"
        )
    return "\n".join(lines)


# Wording the screen must never show: the periods as letters, or a signed number.
_BAD_WORDING = re.compile(r"dönem\s*[ab]\b|%\s?-\s?\d|(?<!\S)-\d|\(\s?-\d", re.IGNORECASE)


def accept_answer(answer: str, facts: str) -> str | None:
    """The answer trimmed to two sentences, or None when it is empty, uses a number that is not
    written in the facts (the model must not calculate) or calls a period "Dönem A / B" or
    writes a signed number."""
    text = " ".join(answer.split())
    if not text or _BAD_WORDING.search(text):
        return None
    allowed = set(_NUMBER.findall(facts))
    if any(number not in allowed for number in _NUMBER.findall(text)):
        return None
    sentences = re.split(r"(?<=[.!?])\s+", text)
    text = " ".join(sentences[:MAX_SENTENCES])
    if len(text) > MAX_CHARS:
        return None
    return text


class CommentaryCache:
    """A small time-limited cache: (user id, hash of the facts) -> answer (also a None answer is
    not stored, so a failed call is tried again next time)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._items: OrderedDict[tuple[uuid.UUID, str], tuple[float, str]] = OrderedDict()

    @staticmethod
    def key(user_id: uuid.UUID, facts: str) -> tuple[uuid.UUID, str]:
        return user_id, hashlib.sha256(facts.encode("utf-8")).hexdigest()

    def get(self, key: tuple[uuid.UUID, str]) -> str | None:
        item = self._items.get(key)
        if item is None:
            return None
        stored_at, text = item
        if self._clock() - stored_at > CACHE_TTL_SECONDS:
            del self._items[key]
            return None
        return text

    def put(self, key: tuple[uuid.UUID, str], text: str) -> None:
        self._items[key] = (self._clock(), text)
        self._items.move_to_end(key)
        while len(self._items) > CACHE_SIZE:
            self._items.popitem(last=False)


def write_commentary(
    provider: AIProvider | None,
    cache: CommentaryCache,
    user_id: uuid.UUID,
    result: CompareOut,
) -> str | None:
    """Blocking (the provider is synchronous): call it in a worker thread."""
    if provider is None:
        return None
    facts = build_facts(result)
    key = cache.key(user_id, facts)
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        answer = provider.write_commentary(facts)
    except ProviderError:
        logger.warning("commentary_failed")
        return None
    except Exception:  # noqa: BLE001  (the commentary is optional: never break the screen)
        logger.warning("commentary_failed")
        return None
    accepted = accept_answer(answer, facts)
    if accepted is None:
        logger.warning("commentary_rejected")
        return None
    cache.put(key, accepted)
    return accepted
