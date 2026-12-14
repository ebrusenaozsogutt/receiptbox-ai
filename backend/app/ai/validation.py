"""The deterministic validation engine (spec 5.3) and per-field confidence (spec 5.4).

Input: the model's raw answer (plain strings) and the masked receipt text it was made from.
Output: a `ReceiptExtraction` with real dates and `Decimal` amounts, plus a HIGH / MEDIUM / LOW
confidence for each field, plus a list of issue codes (fixed strings, never receipt content).

Principles:
* The model's numbers are never trusted: every amount, date and time is parsed here and must be
  found in the receipt text. A value that is not in the text is not "corrected", it is dropped
  (date, time, installment count) or marked LOW (total, items).
* Nothing is guessed: a missing date stays null.
* Money is parsed into integer kuruş; `Decimal` appears only in the public shape.
"""

import re
from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal, InvalidOperation

from app.ai.schemas import Confidence, RawReceiptExtraction, ReceiptExtraction, ReceiptItem
from app.ai.slip_installments import SlipInstallments, find_slip_installments
from app.core.money import MoneyParseError, parse_money_to_minor
from app.core.text import turkish_upper

MAX_TOTAL_MINOR = 100_000_000  # 1,000,000 TRY: the total must be below this
ITEM_SUM_TOLERANCE_MINOR = 5  # ±0.05 TRY ...
ITEM_SUM_TOLERANCE_SHARE = 0.01  # ... or ±1% of the total, whichever is larger
MAX_RECEIPT_AGE_YEARS = 5
MERCHANT_HEADER_LINES = 8
MAX_INSTALLMENTS = 60
_MAX_QUANTITY = Decimal("999999999")

FIELDS = (
    "merchant",
    "date",
    "time",
    "total",
    "payment_method",
    "installment_count",
    "items",
)


class ExtractionRejected(Exception):
    """The extraction is not credible at all (the amount is absurd). No observation is made."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class ParsedItem:
    """An item ready to be stored: money as integer kuruş."""

    name_raw: str
    quantity: Decimal | None
    unit_price_minor: int | None
    total_price_minor: int | None


@dataclass
class ValidationResult:
    extraction: ReceiptExtraction
    confidence: dict[str, Confidence]
    issues: list[str] = field(default_factory=list)
    total_minor: int | None = None
    items: list[ParsedItem] = field(default_factory=list)
    discount_minor: int = 0  # sum of discount lines (INDIRIM...), not stored as items
    vat_added_minor: int | None = None  # the KDV amount that explained the sum (items_before_vat)


# ---- text helpers ----------------------------------------------------------------------------

_ASCII_LETTERS = str.maketrans("İŞĞÜÖÇ", "ISGUOC")


def fold(text: str) -> str:
    """Uppercase and drop Turkish diacritics, so "İNDİRİM", "indirim" and "INDIRIM" are equal."""
    return turkish_upper(text).translate(_ASCII_LETTERS)


_MONEY_TOKEN = re.compile(r"\d[\d.,]*\d|\d")
# A four-digit year may be followed directly by the time ("04/09/202614:42"): some receipt
# printers (and the OCR) glue them together. Real-data finding 2026-12-02: "24 07 2026" (spaces
# as separators) and the glued form were both rejected, so no date was read.
_YEAR_END = r"(?=\D|\d{2}:\d{2}|$)"
_DATE_IN_TEXT = re.compile(
    r"(?<!\d)(\d{4})\s?-\s?(\d{1,2})\s?-\s?(\d{1,2})(?!\d)"  # 2026-11-14
    rf"|(?<!\d)(\d{{1,2}})\s?[./-]\s?(\d{{1,2}})\s?[./-]\s?(\d{{4}}){_YEAR_END}"  # 14.11.2026
    r"|(?<!\d)(\d{1,2})\s?[./-]\s?(\d{1,2})\s?[./-]\s?(\d{2})(?!\d)"  # 14/11/26
    rf"|(?<!\d)(\d{{1,2}}) (\d{{1,2}}) (\d{{4}}){_YEAR_END}"  # 24 07 2026
)
_TIME_IN_TEXT = re.compile(
    r"(?:(?<!\d)|(?<=[./-]\d{4}))([01]?\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?(?!\d)"
)
_WORD_SPLIT = re.compile(r"[^A-Z0-9]+")


# OCR noise inside amounts (real-data findings 2026-12-04): a space after the decimal separator
# ("57. 50", "*55, 31"), a letter read for a digit in the decimals ("1013, S0", "385, O0") and a
# dot used for both thousands and decimals ("5.800.00"). Only O/o -> 0 and S/s -> 5 are repaired,
# and only right next to a digit or a separator, so words are never touched.
_NOISY_AMOUNT = re.compile(r"(?<![\dA-Za-z])\d[\d.,]*[.,]\s?[\dOoSs]{2}(?![\dA-Za-z])")
_OCR_DIGITS = str.maketrans({"O": "0", "o": "0", "S": "5", "s": "5"})
_LETTER_FOR_DIGIT = re.compile(r"(?<=[\d.,])[OoSs]+|[OoSs]+(?=[\d.,])")
_DOT_AS_DECIMAL = re.compile(r"^([*₺]?\d{1,3}(?:\.\d{3})+)\.(\d{2})$")


def _repair_amount(value: str) -> str:
    text = re.sub(r"\s+", "", value)
    text = _LETTER_FOR_DIGIT.sub(lambda m: m.group().translate(_OCR_DIGITS), text)
    return _DOT_AS_DECIMAL.sub(lambda m: f"{m.group(1)},{m.group(2)}", text)


def parse_amount(value: str) -> int:
    """`parse_money_to_minor`, then once more after repairing OCR noise. Raises
    `MoneyParseError` when neither works. Nothing is computed: only characters are mapped."""
    try:
        return parse_money_to_minor(value)
    except MoneyParseError:
        if not any(char.isdigit() for char in value):
            raise
        repaired = _repair_amount(value)
        if repaired == value:
            raise
        return parse_money_to_minor(repaired)


def _money_values_in(text: str) -> set[int]:
    found: set[int] = set()
    tokens = _MONEY_TOKEN.findall(text) + _NOISY_AMOUNT.findall(text)
    for token in tokens:
        try:
            found.add(parse_amount(token))
        except MoneyParseError:
            continue
    return found


def _vat_amounts_in(text: str) -> set[int]:
    """Amounts printed on lines that mention KDV (VAT): candidates for "the items are listed
    before VAT". Column layouts put the labels and the values in any order, so every amount of
    such a line is a candidate."""
    found: set[int] = set()
    for line in text.splitlines():
        if "KDV" in fold(line):
            found |= _money_values_in(line)
    return found


def _dates_in(text: str) -> set[date]:
    found: set[date] = set()
    for match in _DATE_IN_TEXT.finditer(text):
        groups = match.groups()
        try:
            if groups[0] is not None:
                found.add(date(int(groups[0]), int(groups[1]), int(groups[2])))
                continue
            # day, month, year: the first of the three day-first forms that matched
            day, month, year_text = next(
                groups[start : start + 3] for start in (3, 6, 9) if groups[start] is not None
            )
            year = int(year_text)
            year += 2000 if year < 100 else 0
            found.add(date(year, int(month), int(day)))
        except ValueError:
            continue
    return found


def _times_in(text: str) -> set[time]:
    return {time(int(m.group(1)), int(m.group(2))) for m in _TIME_IN_TEXT.finditer(text)}


def _parse_date(raw: str) -> date | None:
    dates = _dates_in(raw)
    return next(iter(dates)) if len(dates) == 1 else None


def _parse_time(raw: str) -> time | None:
    times = _times_in(raw)
    return next(iter(times)) if len(times) == 1 else None


def _parse_quantity(raw: str | None) -> Decimal | None:
    if raw is None:
        return None
    match = re.match(r"\s*(\d+(?:[.,]\d{1,3})?)", raw)
    if not match:
        return None
    try:
        value = Decimal(match.group(1).replace(",", "."))
    except InvalidOperation:
        return None
    return value if 0 < value <= _MAX_QUANTITY else None


def _decimal(minor: int | None) -> Decimal | None:
    return None if minor is None else Decimal(minor).scaleb(-2)


def _years_ago(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 February
        return day.replace(year=day.year - years, day=28)


# ---- the engine ------------------------------------------------------------------------------


def validate_receipt(raw: RawReceiptExtraction, masked_text: str, today: date) -> ValidationResult:
    """Parse the model's answer, check it against the text and rate every field.

    Raises `ExtractionRejected` when the total is not a sane amount (spec 5.3, last row).
    """
    issues: list[str] = []
    confidence: dict[str, Confidence] = {}
    folded_text = fold(masked_text)

    # --- total ---------------------------------------------------------------------------------
    total_minor: int | None = None
    if raw.total is None or not raw.total.strip():
        issues.append("total_missing")
        confidence["total"] = Confidence.LOW
    else:
        try:
            total_minor = parse_amount(raw.total)
        except MoneyParseError:
            issues.append("total_unparseable")
            confidence["total"] = Confidence.LOW
    if total_minor is not None:
        if not 0 < total_minor < MAX_TOTAL_MINOR:
            raise ExtractionRejected("total_not_sane")
        if total_minor in _money_values_in(masked_text):
            confidence["total"] = Confidence.HIGH
        else:
            issues.append("total_not_in_text")
            confidence["total"] = Confidence.LOW

    # --- items ---------------------------------------------------------------------------------
    items, discount_minor = _parse_items(raw, issues)
    vat_amounts = _vat_amounts_in(masked_text)
    attempt: list[str] = []
    confidence["items"], vat_added_minor = rate_items(
        items, discount_minor, total_minor, attempt, vat_amounts=vat_amounts
    )
    if "items_sum_mismatch" in attempt:
        printed = _printed_line_amounts(items, _money_values_in(masked_text))
        if printed is not None:
            retry: list[str] = []
            level, vat = rate_items(
                printed, discount_minor, total_minor, retry, vat_amounts=vat_amounts
            )
            if level == Confidence.HIGH:
                items, confidence["items"], vat_added_minor = printed, level, vat
                attempt = [*retry, "item_totals_as_printed"]
    issues.extend(attempt)

    # --- date ----------------------------------------------------------------------------------
    parsed_date = _check_date(raw.date, masked_text, today, issues)
    confidence["date"] = Confidence.HIGH if parsed_date else Confidence.LOW

    # --- time ----------------------------------------------------------------------------------
    parsed_time = _check_time(raw.time, masked_text, issues)
    confidence["time"] = Confidence.HIGH if parsed_time else Confidence.LOW

    # --- merchant ------------------------------------------------------------------------------
    merchant = raw.merchant_raw.strip() if raw.merchant_raw and raw.merchant_raw.strip() else None
    confidence["merchant"] = _rate_merchant(merchant, masked_text, issues)

    # --- payment method ------------------------------------------------------------------------
    payment_method, confidence["payment_method"] = _check_payment(
        raw.payment_method, folded_text, issues
    )

    # --- installments --------------------------------------------------------------------------
    installment_count, confidence["installment_count"], slip = _check_installments(
        raw.installment_count, folded_text, total_minor, issues
    )
    slip_amount = (
        slip.amount_minor if slip is not None and slip.count == installment_count else None
    )
    slip_payable = (
        slip.total_payable_minor if slip is not None and slip.count == installment_count else None
    )

    extraction = ReceiptExtraction(
        merchant_raw=merchant,
        date=parsed_date,
        time=parsed_time,
        total=_decimal(total_minor),
        currency="TRY",
        payment_method=payment_method,
        installment_count=installment_count,
        items=[
            ReceiptItem(
                name_raw=item.name_raw,
                quantity=item.quantity,
                unit_price=_decimal(item.unit_price_minor),
                total_price=_decimal(item.total_price_minor),
            )
            for item in items
        ],
        discount_total=_decimal(discount_minor) if discount_minor else None,
        vat_added=_decimal(vat_added_minor),
        installment_amount=_decimal(slip_amount),
        installment_total_payable=_decimal(slip_payable),
    )
    return ValidationResult(
        extraction=extraction,
        confidence={name: confidence[name] for name in FIELDS},
        issues=issues,
        total_minor=total_minor,
        items=items,
        discount_minor=discount_minor,
        vat_added_minor=vat_added_minor,
    )


def _printed_line_amounts(items: list[ParsedItem], printed: set[int]) -> list[ParsedItem] | None:
    """Real-data finding 2026-12-13 (dev split, P-121): on receipts with the columns
    `Miktar  Fiyat` the one amount of a line is what the line costs, but the model put it in
    `unit_price` and wrote quantity x amount as `total_price` (`3  48,00` became 144,00), a number
    that is printed nowhere. Here such a line takes the amount that IS printed as its total and
    loses the unit price. Nothing is computed; the caller keeps the result only if the items then
    add up to the total."""
    changed = False
    result: list[ParsedItem] = []
    for item in items:
        if (
            item.unit_price_minor is not None
            and item.total_price_minor is not None
            and item.quantity not in (None, Decimal(1))
            and item.total_price_minor not in printed
            and item.unit_price_minor in printed
        ):
            result.append(
                ParsedItem(
                    name_raw=item.name_raw,
                    quantity=item.quantity,
                    unit_price_minor=None,
                    total_price_minor=item.unit_price_minor,
                )
            )
            changed = True
        else:
            result.append(item)
    return result if changed else None


def _parse_items(raw: RawReceiptExtraction, issues: list[str]) -> tuple[list[ParsedItem], int]:
    """Returns (items to store, sum of discount lines in kuruş). Discount lines are not stored
    (the database holds no negative amounts) but they count in the sum check."""
    items: list[ParsedItem] = []
    discount_minor = 0
    discount_names: set[str] = set()
    for raw_item in raw.items:
        name = raw_item.name_raw.strip()
        if not name:
            continue
        # A discount is a line named INDIRIM / ISKONTO / KAMPANYA, or any line whose amount is
        # printed with a minus sign (real-data finding 2026-12-02: "<product> IND %10  -1.300,21"
        # has the product's name, so the name alone does not say it is a discount).
        is_negative = _is_negative(raw_item.total_price)
        if is_negative or re.search(r"\b(INDIRIM|ISKONTO|KAMPANYA)\b", fold(name)):
            # Only the size of the discount matters.
            # The sign may also be printed after the amount (`50,05-`, real-data finding
            # 2026-12-13): it was left on and the discount was lost as "unparseable".
            amount = (raw_item.total_price or "").strip().lstrip("-−–(").rstrip(")-−–").strip()
            discount_minor += _money_or_none(amount, issues) or 0
            discount_names.add(fold(name))
            continue
        unit_minor = _money_or_none(raw_item.unit_price, issues)
        total_minor = _money_or_none(raw_item.total_price, issues)
        items.append(
            ParsedItem(
                name_raw=name,
                quantity=_parse_quantity(raw_item.quantity),
                unit_price_minor=unit_minor,
                total_price_minor=total_minor,
            )
        )
    # A line without any amount that repeats the name of a discount is the label printed above the
    # discount's amount, not a purchased product.
    items = [
        item
        for item in items
        if not (
            fold(item.name_raw) in discount_names
            and item.quantity is None
            and item.unit_price_minor is None
            and item.total_price_minor is None
        )
    ]
    return items, discount_minor


def _is_negative(value: str | None) -> bool:
    """An amount printed with a minus sign: `-1.300,21`, `−20,00`, `20,00-` or `(20,00)`."""
    if value is None or not any(char.isdigit() for char in value):
        return False
    text = value.strip()
    return text.startswith(("-", "−", "–", "(")) or text.endswith(("-", "−", "–", ")"))


def _money_or_none(value: str | None, issues: list[str]) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return parse_amount(value)
    except MoneyParseError:
        if "item_price_unparseable" not in issues:
            issues.append("item_price_unparseable")
        return None


def rate_items(
    items: list[ParsedItem],
    discount_minor: int,
    total_minor: int | None,
    issues: list[str],
    *,
    vat_amounts: set[int] | frozenset[int] = frozenset(),
) -> tuple[Confidence, int | None]:
    """Spec 5.3: the items (minus discounts) must add up to the total. Some receipts list the
    items before VAT and add the VAT at the end: then items + one VAT amount printed on a KDV line
    must give the total (owner report 2026-12-04, issue `items_before_vat`).

    Returns the confidence and the VAT amount that explained the sum (None when none was needed),
    so the review screen can show and use it too (P-121)."""
    if not items:
        issues.append("no_items")
        return Confidence.LOW, None
    if any(item.total_price_minor is None for item in items):
        issues.append("item_price_missing")
        return Confidence.MEDIUM, None
    if total_minor is None:
        issues.append("total_missing_for_sum_check")
        return Confidence.MEDIUM, None
    items_sum = sum(item.total_price_minor or 0 for item in items) - discount_minor
    tolerance = max(ITEM_SUM_TOLERANCE_MINOR, round(total_minor * ITEM_SUM_TOLERANCE_SHARE))
    if abs(items_sum - total_minor) <= tolerance:
        return Confidence.HIGH, None
    for vat in sorted(vat_amounts):
        if 0 < vat < total_minor and abs(items_sum + vat - total_minor) <= tolerance:
            issues.append("items_before_vat")
            return Confidence.HIGH, vat
    issues.append("items_sum_mismatch")
    return Confidence.LOW, None


def _check_date(raw: str | None, masked_text: str, today: date, issues: list[str]) -> date | None:
    if raw is None or not raw.strip():
        issues.append("date_missing")
        return None
    parsed = _parse_date(raw)
    if parsed is None:
        issues.append("date_unparseable")
        return None
    if parsed > today + timedelta(days=1):
        issues.append("date_in_future")
        return None
    if parsed < _years_ago(today, MAX_RECEIPT_AGE_YEARS):
        issues.append("date_too_old")
        return None
    if parsed not in _dates_in(masked_text):
        issues.append("date_not_in_text")
        return None
    return parsed


def _check_time(raw: str | None, masked_text: str, issues: list[str]) -> time | None:
    if raw is None or not raw.strip():
        issues.append("time_missing")
        return None
    parsed = _parse_time(raw)
    if parsed is None:
        issues.append("time_unparseable")
        return None
    if parsed not in _times_in(masked_text):
        issues.append("time_not_in_text")
        return None
    return parsed


def _rate_merchant(merchant: str | None, masked_text: str, issues: list[str]) -> Confidence:
    if merchant is None:
        issues.append("merchant_missing")
        return Confidence.LOW
    tokens = [t for t in _WORD_SPLIT.split(fold(merchant)) if len(t) >= 2]
    if not tokens:
        issues.append("merchant_not_in_header")
        return Confidence.LOW
    lines = [line for line in masked_text.splitlines() if line.strip()][:MERCHANT_HEADER_LINES]
    header_words = set(_WORD_SPLIT.split(fold("\n".join(lines))))
    found = sum(1 for token in tokens if token in header_words)
    if found == len(tokens):
        return Confidence.HIGH
    if found * 2 >= len(tokens):
        issues.append("merchant_partly_in_header")
        return Confidence.MEDIUM
    issues.append("merchant_not_in_header")
    return Confidence.LOW


_CARD_EVIDENCE = re.compile(r"\b(KART|KARTI|POS|VISA|MASTERCARD|MASTER|TROY|ONAY KODU)\b")
_CASH_EVIDENCE = re.compile(r"\bNAKIT\b")


def _check_payment(declared: str, folded_text: str, issues: list[str]) -> tuple[str, Confidence]:
    if declared == "CARD" and _CARD_EVIDENCE.search(folded_text):
        return "CARD", Confidence.HIGH
    if declared == "CASH" and _CASH_EVIDENCE.search(folded_text):
        return "CASH", Confidence.HIGH
    issues.append("payment_not_in_text" if declared != "UNKNOWN" else "payment_unknown")
    return "UNKNOWN", Confidence.LOW


def _check_installments(
    declared: int | None, folded_text: str, total_minor: int | None, issues: list[str]
) -> tuple[int | None, Confidence, SlipInstallments | None]:
    """The installment count (P-044), now with the plan the slip prints (P-125): the slip's own
    words are the evidence. A count the model did not see but the text prints is taken (it is in
    the text); a count the model gave that the text contradicts is replaced by the printed one."""
    slip = find_slip_installments(folded_text, total_minor)
    if slip is not None:
        issues.extend(slip.issues)
    printed = slip.count if slip is not None else None
    if declared is not None and declared != 1 and not 2 <= declared <= MAX_INSTALLMENTS:
        issues.append("installment_out_of_range")
        declared = None
    if declared is None or declared == 1:  # 1 = a single payment, nothing to report
        if printed is not None:
            return printed, Confidence.HIGH, slip
        if slip is not None or re.search(r"\bTAKSIT", folded_text):
            issues.append("installment_marker_without_count")
            return None, Confidence.MEDIUM, slip
        return None, Confidence.HIGH, None
    if printed is not None:
        if printed == declared:
            return declared, Confidence.HIGH, slip
        issues.append("installment_count_corrected")
        return printed, Confidence.MEDIUM, slip
    numbers = {int(n) for n in re.findall(r"\bTAKSIT[^0-9\n]{0,25}(\d{1,2})\b", folded_text)}
    if declared in numbers:
        return declared, Confidence.HIGH, slip
    issues.append("installment_not_in_text")
    return None, Confidence.LOW, slip
    numbers = re.findall(r"\bTAKSIT[^0-9\n]{0,25}(\d{1,2})\b", folded_text)
    if str(declared) in numbers:
        return declared, Confidence.HIGH
    issues.append("installment_not_in_text")
    return None, Confidence.LOW
