"""The made-up story of the jury demo (P16), used by two scripts:

- seed_demo.py puts the last three months of it into the demo account;
- demo_images.py draws the receipts and the bank screen that are read live in the demo.

All shops are real names with invented purchases. Amounts are kuruş. Dates are relative to the
day of the demo, so a fresh seed always looks like today.
"""

from dataclasses import dataclass
from datetime import date, time, timedelta

from app.models.enums import CategoryKey, Channel
from app.services.installment_schedule import add_months, first_of_month

MONTHS_TR = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")


def money(minor: int) -> str:
    """184550 -> "1.845,50"."""
    lira, kurus = divmod(minor, 100)
    return f"{lira:,}".replace(",", ".") + f",{kurus:02d}"


@dataclass(frozen=True)
class Receipt:
    merchant_raw: str  # as printed
    merchant: str  # as the user keeps it
    category: CategoryKey
    at: time
    items: tuple[tuple[str, int], ...]
    channel: Channel = Channel.IN_STORE

    @property
    def total(self) -> int:
        return sum(price for _, price in self.items)

    def lines(self, day: date) -> list[str]:
        """The text of the receipt, line by line; the price is after the last tab."""
        return [
            self.merchant_raw,
            "ORNEK FIS - DEMO VERISI",
            f"TARIH: {day:%d.%m.%Y}   SAAT: {self.at:%H:%M}",
            "FIS NO: 0042",
            *(f"{name}\t*{money(price)}" for name, price in self.items),
            f"TOPLAM\t*{money(self.total)}",
            f"KREDI KARTI\t*{money(self.total)}",
        ]


@dataclass(frozen=True)
class BankLine:
    merchant_raw: str
    minor: int
    at: time | None = None
    installment: tuple[int, int] | None = None

    @property
    def installment_text(self) -> str | None:
        return f"{self.installment[0]}/{self.installment[1]}" if self.installment else None


def bank_date(day: date) -> str:
    return f"{day.day} {MONTHS_TR[day.month - 1]} {day.year}"


def bank_lines(rows: list[tuple[date, BankLine]]) -> list[str]:
    """The text of a card screen: shop and amount, then the date (and k/n) below."""
    text = ["Kart Hareketleri", "ORNEK EKRAN - DEMO VERISI"]
    for day, row in rows:
        text.append(f"{row.merchant_raw}\t-{money(row.minor)} TL")
        below = bank_date(day) + (f" {row.at:%H:%M}" if row.at else "")
        if row.installment_text:
            below += f"  Taksit {row.installment_text}"
        text.append(below)
    return text


# ---- what is already in the account ------------------------------------------------------------


@dataclass(frozen=True)
class Entry:
    """One purchase of the story. A receipt, a bank row, both (they are merged), or neither
    (typed by hand)."""

    merchant: str
    category: CategoryKey
    receipt: Receipt | None = None
    bank: BankLine | None = None
    total: int = 0  # only when typed by hand
    channel: Channel = Channel.IN_STORE
    installments: int | None = None


def _receipt(
    raw: str, merchant: str, category: CategoryKey, at: time, *items: tuple[str, int]
) -> Entry:
    return Entry(merchant, category, receipt=Receipt(raw, merchant, category, at, items))


def _bank(raw: str, merchant: str, category: CategoryKey, minor: int) -> Entry:
    return Entry(merchant, category, bank=BankLine(raw, minor))


def _payment(raw: str, minor: int, seq: int, count: int) -> Entry:
    """The bank row of one installment: it joins the plan, it is no purchase of its own."""
    return Entry(raw, CategoryKey.OTHER, bank=BankLine(raw, minor, installment=(seq, count)))


def _both(
    raw_bank: str,
    raw: str,
    merchant: str,
    category: CategoryKey,
    at: time,
    *items: tuple[str, int],
) -> Entry:
    receipt = Receipt(raw, merchant, category, at, items)
    return Entry(merchant, category, receipt=receipt, bank=BankLine(raw_bank, receipt.total, at))


G, F, T = CategoryKey.GROCERY, CategoryKey.FOOD_DRINK, CategoryKey.TRANSPORT

SOFA = Entry(
    "Hepsiburada",
    CategoryKey.HOME,
    total=7_499_40,
    channel=Channel.ONLINE,
    installments=6,
)
LAPTOP = Entry(
    "Vatan Bilgisayar",
    CategoryKey.TECHNOLOGY,
    total=32_998_80,
    channel=Channel.IN_STORE,
    installments=12,
)
SOFA_PAYMENT, LAPTOP_PAYMENT = 1_249_90, 2_749_90

TWO_MONTHS_AGO = [
    (3, _receipt("MIGROS TICARET A.S.", "Migros", G, time(18, 42),
                 ("PEYNIR 1KG", 389_90), ("ZEYTINYAGI 2L", 649_80), ("KAHVE 250G", 244_90))),
    (8, _bank("SHELL PETROL ISTANBUL", "Shell", CategoryKey.FUEL, 1_850_00)),
    (10, SOFA),
    (12, _payment("HEPSIBURADA", SOFA_PAYMENT, 1, 6)),
    (17, _both("STARBUCKS COFFEE", "STARBUCKS COFFEE", "Starbucks", F, time(16, 5),
               ("LATTE GRANDE", 155_00), ("CHEESECAKE", 110_00))),
    (22, _bank("A101 YENI MAGAZACILIK", "A101", G, 742_35)),
    (26, _receipt("LC WAIKIKI MAGAZACILIK", "LC Waikiki", CategoryKey.CLOTHING, time(14, 20),
                  ("ERKEK GOMLEK", 449_95), ("KAZAK", 499_95))),
]  # fmt: skip
LAST_MONTH = [
    (2, _bank("BIM BIRLESIK MAGAZALAR", "BİM", G, 688_20)),
    (5, LAPTOP),
    (7, _payment("VATAN BILGISAYAR", LAPTOP_PAYMENT, 1, 12)),
    (12, _payment("HEPSIBURADA", SOFA_PAYMENT, 2, 6)),
    (6, _receipt("MIGROS TICARET A.S.", "Migros", G, time(19, 12),
                 ("DANA KIYMA 1KG", 549_90), ("DETERJAN 4L", 612_60), ("MEYVE SEBZE", 349_95))),
    (9, _bank("OPET AKARYAKIT", "Opet", CategoryKey.FUEL, 1_900_00)),
    (15, _bank("BITAKSI", "BiTaksi", T, 245_00)),
    (18, _both("KAHVE DUNYASI", "KAHVE DUNYASI", "Kahve Dünyası", F, time(11, 30),
               ("TURK KAHVESI", 130_00), ("CIKOLATALI PASTA", 180_00))),
    (21, Entry("Semt pazarı", G, total=480_00)),
    (25, _bank("TRENDYOL.COM", "Trendyol", CategoryKey.CLOTHING, 899_00)),
    (27, _bank("A101 YENI MAGAZACILIK", "A101", G, 926_70)),
]  # fmt: skip
# This month: spread over the days up to today, in this order.
TV = _receipt("TEKNOSA IC VE DIS TIC. A.S.", "Teknosa", CategoryKey.TECHNOLOGY, time(17, 8),
              ("SAMSUNG 55 QLED TV", 18_999_00))  # fmt: skip
THIS_MONTH = [
    _receipt("MIGROS TICARET A.S.", "Migros", G, time(18, 3),
             ("HAFTALIK MARKET", 1_495_80), ("TEMIZLIK URUNLERI", 650_00)),
    TV,
    _bank("STARBUCKS COFFEE", "Starbucks", F, 285_00),
    _bank("A101 YENI MAGAZACILIK", "A101", G, 1_274_50),
    _bank("BITAKSI", "BiTaksi", T, 312_50),
    _both("KOFTECI YUSUF", "KOFTECI YUSUF", "Köfteci Yusuf", F, time(20, 15),
          ("KOFTE PORSIYON X2", 640_00), ("AYRAN X2", 120_00)),
    Entry("Merkez Eczanesi", CategoryKey.HEALTH_CARE, total=245_00),
    _both("BIM BIRLESIK MAGAZALAR", "BIM BIRLESIK MAGAZALAR A.S.", "BİM", G, time(12, 47),
          ("TEMEL GIDA", 1_430_00), ("BEBEK BEZI", 550_00)),
]  # fmt: skip
# Bought two years ago less 20 days: the legal warranty ends in 20 days.
AIRPODS = Entry("Teknosa", CategoryKey.TECHNOLOGY, total=8_999_00)
AIRPODS_WARRANTY_LEFT = 20
TV_RETURN_LEFT = 2

GROCERY_BUDGET = 6_000_00  # 5.400,30 TL spent: 90 %
TECHNOLOGY_BUDGET = 25_000_00  # 75 %; the live MediaMarkt receipt takes it over 80 %


def day_of_this_month(index: int, count: int, today: date) -> date:
    """The first entry on the 1st, the last one today."""
    return today.replace(day=1 + index * (today.day - 1) // max(1, count - 1))


# ---- what is read live in the demo -------------------------------------------------------------

LIVE_MIGROS = Receipt(
    "MIGROS TICARET A.S.",
    "Migros",
    G,
    time(19, 24),
    (("SUT 1L", 54_90), ("YUMURTA 15LI", 112_50), ("CAY 1KG", 219_95), ("EKMEK", 30_00)),
)
LIVE_MEDIAMARKT = Receipt(
    "MEDIA MARKT TURKIYE TICARET",
    "MediaMarkt",
    CategoryKey.TECHNOLOGY,
    time(20, 10),
    (("SONY KULAKLIK WH-CH720N", 4_299_00),),
)
LIVE_BANK = [
    BankLine("MIGROS TICARET A.S.", LIVE_MIGROS.total, LIVE_MIGROS.at),
    BankLine("HEPSIBURADA", SOFA_PAYMENT, time(9, 0), (3, 6)),
    BankLine("STARBUCKS COFFEE", 195_00, time(8, 50)),
    BankLine("BITAKSI", 168_40, time(8, 15)),
]


def live_day(today: date) -> date:
    """Yesterday evening, but never in the month before (the demo looks at this month)."""
    return max(today - timedelta(days=1), first_of_month(today))


def month_day(today: date, months_before: int, day: int) -> date:
    return add_months(first_of_month(today), -months_before).replace(day=day)
