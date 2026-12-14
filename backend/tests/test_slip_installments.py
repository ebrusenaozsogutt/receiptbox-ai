"""The installment plan printed on a receipt / POS slip (P-125). Synthetic slips only: the shops,
numbers and amounts are made up, the layouts follow the owner's slips (masked, not in git)."""

from datetime import date

import pytest

from app.ai.schemas import RawReceiptExtraction
from app.ai.slip_installments import find_slip_installments
from app.ai.validation import fold, validate_receipt

TODAY = date(2026, 12, 14)

# Layout of a QNB-style slip: "(3 TAKSİT)", the total, then "(3 x amount TL)".
SLIP_TIMES_IN_BRACKETS = """ORNEK LUKS
ISTANBUL-AVR/BAGCILAR
05/10/2026 14:20
**** **** **** [CARD]
KARTSIZ SATIŞ
(3 TAKSİT)
TOPLAM 30.400,00 TL
(3 x 10.133,30 TL)
KARŞILIĞI MAL / HİZMET ALDIM
ONAY KODU:123456
"""

# Layout of a Garanti-style "MO-TO SEÇMELİ TAKSİT" slip: "ÖDEME PLANI / 03 TAKSİTLİ X amount".
SLIP_PAYMENT_PLAN = """ORNEK GIDA A.S
KONYA
25/11/2026-08:33
MO-TO SEÇMELİ TAKSİT
SEÇMELİ TAKSİT TUTARI
95.000,00 TL
ÖDEME PLANI
03 TAKSİTLİ X 31.666,66 TL
ONAY NUMARASI:141943
"""

SLIP_OCR_DOTTED = SLIP_PAYMENT_PLAN.replace("95.000,00", "130.000,00").replace(
    "31.666,66", "43.333.33"
)  # OCR read the last comma as a dot

SLIP_STAR_TK = """ORNEK ELEKTRONIK
12/11/2026 10:05
SATIS TUTARI 3.600,00 TL
3*1200 TK
ONAY KODU 222333
"""

SLIP_COUNT_LINE = """ORNEK MOBILYA
12/11/2026 10:05
TOPLAM 24.000,00 TL
TAKSİT SAYISI: 03
"""

SLIP_PLAIN_X = """ORNEK BEYAZ ESYA
TAKSITLI SATIS
TOPLAM 3.600,00
3 X 1.200,00
"""

SLIP_MARKER_ONLY = """ORNEK SPOR
TAKSİTLİ SATIŞ
TOPLAM 2.400,00 TL
"""

RECEIPT_WITH_QUANTITY = """ORNEK MARKET
3 X 12,50
SU 37,50
TOPLAM 37,50
"""

SLIP_WITH_INTEREST = """ORNEK TEKNOLOJI
TOPLAM 30.000,00 TL
(3 TAKSİT)
3 x 10.300,00 TL
"""


def find(text: str, total_minor: int | None):  # noqa: ANN201
    return find_slip_installments(fold(text), total_minor)


@pytest.mark.parametrize(
    ("text", "total", "count", "amount"),
    [
        (SLIP_TIMES_IN_BRACKETS, 3_040_000, 3, 1_013_330),  # 3 x 10.133,30 = 30.399,90
        (SLIP_PAYMENT_PLAN, 9_500_000, 3, 3_166_666),
        (SLIP_OCR_DOTTED, 13_000_000, 3, 4_333_333),
        (SLIP_STAR_TK, 360_000, 3, 120_000),
        (SLIP_PLAIN_X, 360_000, 3, 120_000),
        (SLIP_COUNT_LINE, 2_400_000, 3, None),
        ("ORNEK\nTOPLAM 1.000,00\n3 TAKSİT\n", 100_000, 3, None),
    ],
)
def test_every_printed_form_gives_the_count_and_the_amount(
    text: str, total: int, count: int, amount: int | None
) -> None:
    found = find(text, total)
    assert found is not None
    assert (found.count, found.amount_minor, found.total_payable_minor) == (count, amount, None)


def test_taksitli_satis_without_a_number_is_a_marker_only() -> None:
    found = find(SLIP_MARKER_ONLY, 240_000)
    assert found is not None and found.count is None


def test_an_item_quantity_line_is_not_an_installment_plan() -> None:
    assert find(RECEIPT_WITH_QUANTITY, 3_750) is None


def test_more_than_the_total_is_a_financing_cost() -> None:
    found = find(SLIP_WITH_INTEREST, 3_000_000)
    assert found is not None
    assert (found.count, found.amount_minor) == (3, 1_030_000)
    assert found.total_payable_minor == 3_090_000


def test_less_than_the_total_is_not_a_plan_amount() -> None:
    text = "ORNEK\nTOPLAM 30.000,00 TL\n(3 TAKSİT)\n3 x 9.000,00 TL\n"
    found = find(text, 3_000_000)
    assert found is not None
    assert (found.count, found.amount_minor) == (3, None)
    assert "installment_amount_mismatch" in found.issues


def test_a_pair_must_agree_with_the_printed_count() -> None:
    text = "ORNEK\nTAKSIT SAYISI: 06\nTOPLAM 3.600,00\n3 X 1.200,00\n"
    found = find(text, 360_000)
    assert found is not None and (found.count, found.amount_minor) == (6, None)


def test_a_button_word_alone_is_nothing() -> None:
    assert find("ORNEK\nTOPLAM 100,00\n", 10_000) is None


# ---- through the validation engine (P-044: the number must be in the text) ----------------


def extraction(total: str, count: int | None) -> RawReceiptExtraction:
    return RawReceiptExtraction(
        merchant_raw="ORNEK LUKS",
        date="05/10/2026",
        time=None,
        total=total,
        payment_method="CARD",
        installment_count=count,
        items=[],
    )


def test_the_model_missed_the_count_the_text_gives_it() -> None:
    result = validate_receipt(extraction("30.400,00", None), SLIP_TIMES_IN_BRACKETS, TODAY)
    assert result.extraction.installment_count == 3
    assert result.confidence["installment_count"].value == "HIGH"
    assert str(result.extraction.installment_amount) == "10133.30"
    assert result.extraction.installment_total_payable is None


def test_taksit_sayisi_03_is_3_and_high() -> None:
    """Before P-125 "03" was compared with "3" as text and the count was dropped."""
    result = validate_receipt(extraction("24.000,00", 3), SLIP_COUNT_LINE, TODAY)
    assert result.extraction.installment_count == 3
    assert "installment_not_in_text" not in result.issues


def test_a_count_the_slip_contradicts_is_replaced_by_the_printed_one() -> None:
    result = validate_receipt(extraction("95.000,00", 6), SLIP_PAYMENT_PLAN, TODAY)
    assert result.extraction.installment_count == 3
    assert result.confidence["installment_count"].value == "MEDIUM"
    assert "installment_count_corrected" in result.issues


def test_a_count_nowhere_in_the_text_is_still_dropped() -> None:
    text = "ORNEK\nTOPLAM 100,00\nKREDI KARTI\n"
    result = validate_receipt(extraction("100,00", 6), text, TODAY)
    assert result.extraction.installment_count is None
    assert "installment_not_in_text" in result.issues


def test_the_financing_cost_reaches_the_extraction() -> None:
    result = validate_receipt(extraction("30.000,00", 3), SLIP_WITH_INTEREST, TODAY)
    assert str(result.extraction.installment_total_payable) == "30900.00"
