"""The installment plan printed on a receipt or a POS slip (P-125). Deterministic, no model.

POS slips print the plan after the payment line. Forms seen on the owner's slips and on common
terminals (the letters are compared without Turkish diacritics, in capitals):

    (3 TAKSİT)                     3 TAKSİT          TAKSİT SAYISI: 03     TAKSİTLİ SATIŞ
    (3 x 10.133,30 TL)             3 X 1.200,00      3*1200 TK
    ÖDEME PLANI / 03 TAKSİTLİ X 31.666,66 TL           AYLIK TAKSİT TUTARI : 3.708,00

What is read: the number of installments `count` and, when printed, the amount of one installment
`amount_minor`. Every number comes from the text (P-044): nothing is computed but the check below.

"3 X 12,50" is also how a receipt prints the quantity of an item. So a "count x amount" pair is only
taken when the text speaks of installments (a TAKSİT word or "TK" after the amount) and when it
fits the total: count x amount within the item tolerance of the total, or above it (a financing
cost: the plan then charges `total_payable_minor`, P-075). A pair that charges less than the total
is not an installment plan.
"""

import re
from dataclasses import dataclass

from app.core.money import MoneyParseError

MIN_COUNT = 2
MAX_COUNT = 36  # the longest plan the app keeps (installment_schedule.MAX_INSTALLMENTS)
TOLERANCE_MINOR = 5  # ±0.05 TRY ... (the item-sum tolerance of P-044)
TOLERANCE_SHARE = 0.01  # ... or 1 % of the total, whichever is larger
# A financing cost above this share of the total is not believed (an item line, not a plan).
MAX_INTEREST_SHARE = 0.5

_AMOUNT = r"(\d[\d.,]*\d|\d)"
_N = r"(?<![\d.,/:])(\d{1,2})"
_TAKSIT_WORD = re.compile(r"TAKS[I1]T")

# 03 TAKSITLI X 31.666,66   3 TAKSIT X 1.200,00
_COUNT_WORD_TIMES_AMOUNT = re.compile(rf"{_N}\s*TAKS[I1]T(?:L[I1])?\s*[X*×]\s*{_AMOUNT}")
# 3 X 1.200,00   (3 x 10.133,30 TL)   3*1200 TK
_COUNT_TIMES_AMOUNT = re.compile(rf"{_N}\s*[X*×]\s*{_AMOUNT}\s*(TL|TK|TRY)?(?![\d.,])")
# TAKSIT SAYISI: 03
_COUNT_AFTER_WORD = re.compile(r"TAKS[I1]T\s*SAY[I1]S[I1]\s*[:.]?\s*(\d{1,2})(?!\d)")
# 3 TAKSIT   (3 TAKSIT)   03 TAKSITLI
_COUNT_BEFORE_WORD = re.compile(rf"{_N}\s*TAKS[I1]T(?:L[I1])?\b")
# AYLIK TAKSIT TUTARI : 3.708,00 (one installment; "SECMELI TAKSIT TUTARI" is the total)
_MONTHLY_AMOUNT = re.compile(rf"AYLIK\s+TAKS[I1]T\s+TUTARI\s*[:.]?\s*{_AMOUNT}")
# "TAKSITLI SATIS" and friends: installments, the count not printed
_MARKER_ONLY = re.compile(r"TAKS[I1]TL[I1]\s+SAT[I1]S|TAKS[I1]TL[I1]\b")


@dataclass(frozen=True)
class SlipInstallments:
    count: int | None  # None: the slip says "taksitli" but prints no count
    amount_minor: int | None = None  # one installment, as printed
    total_payable_minor: int | None = None  # count x amount when it is more than the total
    issues: tuple[str, ...] = ()


def find_slip_installments(folded_text: str, total_minor: int | None) -> SlipInstallments | None:
    """The plan printed in [folded_text] (upper case, no Turkish diacritics), or None when the
    text says nothing about installments. Never raises."""
    speaks_of_installments = bool(_TAKSIT_WORD.search(folded_text))

    counts = {
        int(m[1])
        for pattern in (_COUNT_AFTER_WORD, _COUNT_BEFORE_WORD)
        for m in pattern.finditer(folded_text)
        if MIN_COUNT <= int(m[1]) <= MAX_COUNT
    }
    pairs: list[tuple[int, int]] = []
    for m in _COUNT_WORD_TIMES_AMOUNT.finditer(folded_text):
        _add_pair(pairs, m[1], m[2])
    for m in _COUNT_TIMES_AMOUNT.finditer(folded_text):
        if speaks_of_installments or m[3] == "TK":
            _add_pair(pairs, m[1], m[2])
    for m in _MONTHLY_AMOUNT.finditer(folded_text):
        for count in sorted(counts):
            _add_pair(pairs, str(count), m[1])
    if not counts and not pairs and not speaks_of_installments:
        return None

    issues: list[str] = []
    fitting = [
        (count, amount, payable)
        for count, amount in pairs
        if (not counts or count in counts)
        and (payable := _payable(count, amount, total_minor)) is not False
    ]
    if fitting:
        count, amount, payable = fitting[0]
        return SlipInstallments(count, amount, payable if isinstance(payable, int) else None)
    if pairs:
        issues.append("installment_amount_mismatch")
    if len(counts) == 1:
        return SlipInstallments(counts.pop(), issues=tuple(issues))
    if len(counts) > 1:
        issues.append("installment_counts_differ")
    if counts or _MARKER_ONLY.search(folded_text) or pairs:
        return SlipInstallments(None, issues=tuple(issues))
    return None  # only a word such as "TAKSITLENDIR" or a bank's advertisement


def _add_pair(pairs: list[tuple[int, int]], count_text: str, amount_text: str) -> None:
    count = int(count_text)
    amount = _to_minor(amount_text)
    if MIN_COUNT <= count <= MAX_COUNT and amount:
        pairs.append((count, amount))


def _payable(count: int, amount_minor: int, total_minor: int | None) -> int | None | bool:
    """None: count x amount is the total (within tolerance). An int: it is more, that is what the
    plan charges. False: it does not fit (less than the total, or absurdly more). Without a total
    the pair cannot be checked: it is kept only as it is printed (None)."""
    if total_minor is None:
        return None
    charged = count * amount_minor
    tolerance = max(TOLERANCE_MINOR, round(total_minor * TOLERANCE_SHARE))
    if abs(charged - total_minor) <= tolerance:
        return None
    if total_minor < charged <= total_minor + round(total_minor * MAX_INTEREST_SHARE):
        return charged
    return False


_OCR_DOTTED = re.compile(r"^\d{1,3}(?:\.\d{3})*\.\d{2}$")  # "43.333.33": the last dot is a comma


def _to_minor(text: str) -> int | None:
    from app.ai.validation import parse_amount  # noqa: PLC0415 (validation imports this module)

    try:
        return parse_amount(text)
    except MoneyParseError:
        pass
    if _OCR_DOTTED.match(text):
        head, _, cents = text.rpartition(".")
        try:
            return parse_amount(f"{head.replace('.', '')},{cents}")
        except MoneyParseError:
            return None
    return None
