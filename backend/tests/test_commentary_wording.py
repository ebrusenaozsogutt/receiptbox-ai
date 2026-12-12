"""The AI sentence on the analytics screen: natural period names, unsigned differences, and no
"Dönem A / B" or signed numbers on the screen (owner report 2026-12-12)."""

from datetime import date

import pytest

from app.services.commentary import accept_answer, change_words, period_name


@pytest.mark.parametrize(
    ("first", "last", "name"),
    [
        (date(2026, 12, 1), date(2026, 12, 31), "Aralık 2026"),
        (date(2026, 2, 1), date(2026, 2, 28), "Şubat 2026"),
        (date(2026, 1, 1), date(2026, 12, 31), "2026 yılı"),
        (date(2026, 12, 7), date(2026, 12, 13), "7 Aralık 2026 - 13 Aralık 2026"),
    ],
)
def test_a_period_is_called_by_its_name(first: date, last: date, name: str) -> None:
    assert period_name(first, last) == name


def test_a_difference_has_no_sign_but_a_direction() -> None:
    assert change_words(-789_272) == "7.892,72 TL azalış"
    assert change_words(701_492) == "7.014,92 TL artış"
    assert change_words(0) == "değişim yok"


FACTS = "Toplam değişim: 7.892,72 TL azalış\nDeğişim oranı: %17,4"


@pytest.mark.parametrize(
    "answer",
    [
        "Harcamaların Dönem B'ye göre 7.892,72 TL azaldı.",
        "DÖNEM A toplamı 7.892,72 TL azaldı.",
        "Harcamaların -7.892,72 TL değişti.",
        "Harcamaların %-17,4 değişti.",
        "Harcamaların (-7.892,72 TL) değişti.",
    ],
)
def test_letters_for_periods_and_signed_numbers_are_dropped(answer: str) -> None:
    assert accept_answer(answer, FACTS) is None


def test_a_natural_sentence_is_kept() -> None:
    answer = "Aralık ayında harcaman 7.892,72 TL (%17,4) azaldı."
    assert accept_answer(answer, FACTS + "\nBu dönem: Aralık") == answer
