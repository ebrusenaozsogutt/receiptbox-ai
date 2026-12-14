"""Upcoming installment rows and the original purchase date on the row (P-123, P-124).

The layout is the owner's real card screen of a held-out bank (masked, anonymised into the fixture
`ziraat_2`: names, places and amounts are synthetic). The screenshot was taken on 12 Dec 2026 and
lists six installment rows, ALL dated after that day (14 Dec 2026 ... 19 Feb 2027); each
description starts with the day/month of the original purchase: "19/11 ORNEK SUT ÜRÜNLERİ 02.Tak
BURSA". Before P-123 every one of them was refused (date in the future -> MISSING_DATE).

Three purchases are behind the six rows:
    DENEME-YAYLA PAZAR  14/10  3/3                -> 3 x 4.212,40
    ORNEK SUT ÜRÜNLERİ  19/11  2/4, 3/4, 4/4      -> 4 x 15.556,37
    ORNEK SUT ÜRÜNLERİ  20/10  3/4, 4/4           -> 4 x 28.518,87
FakeProvider only."""

from datetime import date
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.ai.providers.fake import FakeProvider
from app.ai.schemas import RawReceiptExtraction
from app.models.enums import CategoryKey
from tests.p07_helpers import Account, confirm, new_account
from tests.p09_helpers import (
    BANK_FIXTURES,
    EXTRACT_BANK,
    bank_text,
    insert_bank_row,
    purchases,
    save_rows,
)

CAPTURE = date(2026, 12, 12)
PAZAR, SUT_NOV, SUT_OCT = 421_240, 1_555_637, 2_851_887


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.transaction_service.business_today", lambda: CAPTURE)
    monkeypatch.setattr("app.api.installments.business_today", lambda: CAPTURE)


@pytest.fixture(autouse=True)
def provider(api_app: FastAPI) -> FakeProvider:
    fake = FakeProvider.from_directory(Path(BANK_FIXTURES))
    api_app.state.ai_provider = fake
    return fake


async def extract(client: AsyncClient, user: Account, capture: date = CAPTURE) -> dict:
    response = await client.post(
        EXTRACT_BANK,
        json={
            "masked_text": bank_text("ziraat_2"),
            "bank_hint": "ziraat",  # a held-out bank: read without hints (D-013)
            "capture_date": capture.isoformat(),
        },
        headers=user.headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


async def plans_by_total(client: AsyncClient, user: Account) -> dict[int, dict]:
    listing = await purchases(client, user)
    found: dict[int, dict] = {}
    for item in listing["items"]:
        response = await client.get(f"/api/v1/transactions/{item['id']}", headers=user.headers)
        assert response.status_code == 200, response.text
        found[item["total_minor"]] = response.json()
    return found


def statuses(purchase: dict) -> list[str]:
    return [p["status"] for p in purchase["plan"]["payments"]]


async def test_future_installment_rows_are_read_not_refused(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    user = await new_account(api_client, consent=True)

    result = await extract(api_client, user)

    rows = result["rows"]
    assert result["bank_key"] is None and result["skipped"] == []
    assert len(rows) == 6
    assert all(r["status"] == "PENDING_REVIEW" and r["is_future"] for r in rows)
    assert all(r["date"] is not None for r in rows)
    assert {r["merchant_raw"] for r in rows} == {"DENEME-YAYLA PAZAR", "ORNEK SUT ÜRÜNLERİ"}
    first = rows[1]  # "19/11 ORNEK SUT ÜRÜNLERİ 02.Tak BURSA", 19 Dec 2026
    assert (first["installment_seq"], first["installment_count"]) == (2, 4)
    assert first["original_purchase_date"] == "2026-11-19"
    assert first["plan_total_minor"] == 4 * SUT_NOV
    last = rows[5]  # 4/4 on 19 Feb 2027: the purchase year is the latest one before the row
    assert (last["date"], last["original_purchase_date"]) == ("2027-02-19", "2026-11-19")
    # one ESTIMATE per purchase, the other rows of that purchase join its plan
    assert [r["installment"]["state"] for r in rows] == [
        "ESTIMATE",
        "ESTIMATE",
        "ESTIMATE",
        "SAME_PLAN",
        "SAME_PLAN",
        "SAME_PLAN",
    ]


async def test_six_rows_make_three_plans_and_upcoming_payments_stay_expected(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    user = await new_account(api_client, consent=True)
    rows = (await extract(api_client, user))["rows"]

    saved = await save_rows(api_client, user, [r["observation_id"] for r in rows])

    assert saved["skipped"] == [] and saved["suggested"] == []
    assert len(saved["created"]) == 3 and len(saved["linked"]) == 3
    made = await plans_by_total(api_client, user)
    assert set(made) == {3 * PAZAR, 4 * SUT_NOV, 4 * SUT_OCT}
    assert all(p["is_estimated"] for p in made.values())

    pazar, nov, oct_ = made[3 * PAZAR], made[4 * SUT_NOV], made[4 * SUT_OCT]
    # dated the ORIGINAL purchase (spending of that month), first installment in that month
    assert (pazar["purchase_date"], pazar["plan"]["first_due_month"]) == (
        "2026-10-14",
        "2026-10-01",
    )
    assert (nov["purchase_date"], nov["plan"]["first_due_month"]) == ("2026-11-19", "2026-11-01")
    assert (oct_["purchase_date"], oct_["plan"]["first_due_month"]) == ("2026-10-20", "2026-10-01")
    # months before the screenshot month: paid (INFERRED); the rows listed ahead: still EXPECTED
    assert statuses(pazar) == ["INFERRED", "INFERRED", "EXPECTED"]
    assert statuses(nov) == ["INFERRED", "EXPECTED", "EXPECTED", "EXPECTED"]
    assert statuses(oct_) == ["INFERRED", "INFERRED", "EXPECTED", "EXPECTED"]
    # every row is evidence of its purchase, linked to its payment
    assert len(nov["evidence"]) == 3 and len(oct_["evidence"]) == 2
    listing = await purchases(api_client, user)
    assert listing["sum_minor"] == 3 * PAZAR + 4 * SUT_NOV + 4 * SUT_OCT  # no payment added


async def test_importing_the_screenshot_again_duplicates_nothing(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    user = await new_account(api_client, consent=True)
    rows = (await extract(api_client, user))["rows"]
    await save_rows(api_client, user, [r["observation_id"] for r in rows])

    again = await extract(api_client, user)

    assert [r["status"] for r in again["rows"]] == ["DUPLICATE"] * 6
    assert (await purchases(api_client, user))["count"] == 3


async def test_a_later_screenshot_turns_the_charged_payments_observed(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    """The same rows on a screenshot of 25 Jan 2027: everything up to 20 Jan has been charged."""
    user = await new_account(api_client, consent=True)
    rows = (await extract(api_client, user))["rows"]
    await save_rows(api_client, user, [r["observation_id"] for r in rows])

    later = await extract(api_client, user, date(2027, 1, 25))

    assert all(r["status"] == "DUPLICATE" for r in later["rows"])
    made = await plans_by_total(api_client, user)
    assert statuses(made[3 * PAZAR]) == ["INFERRED", "INFERRED", "OBSERVED"]
    assert statuses(made[4 * SUT_NOV]) == ["INFERRED", "OBSERVED", "OBSERVED", "EXPECTED"]
    assert statuses(made[4 * SUT_OCT]) == ["INFERRED", "INFERRED", "OBSERVED", "OBSERVED"]
    assert (await purchases(api_client, user))["count"] == 3


async def test_a_row_saved_before_with_other_text_is_not_a_second_purchase(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    """Before P-124 the row kept "19/11" and the city in its merchant name (another fingerprint)
    and was saved as an estimate. Read again now, the same installment (shop, original date, 2/4,
    amount) finds its payment already linked: DUPLICATE, no second purchase."""
    user = await new_account(api_client, consent=True)
    old = await insert_bank_row(
        api_app,
        user,
        merchant_raw="19/11 ORNEK SUT ÜRÜNLERİ BURSA",
        amount_minor=SUT_NOV,
        day=date(2026, 12, 19),
        seq=2,
        count=4,
        capture=date(2026, 12, 20),
    )
    first = await save_rows(api_client, user, [old])
    assert len(first["created"]) == 1  # the old estimate: 19 Nov, 4 x 15.556,37

    rows = (await extract(api_client, user))["rows"]

    by_seq = {(r["amount_minor"], r["installment_seq"]): r for r in rows}
    assert by_seq[(SUT_NOV, 2)]["status"] == "DUPLICATE"
    assert by_seq[(SUT_NOV, 3)]["installment"]["state"] == "LINK"  # joins the old plan
    pending = [r["observation_id"] for r in rows if r["status"] == "PENDING_REVIEW"]
    saved = await save_rows(api_client, user, pending)
    assert saved["skipped"] == []
    assert (await purchases(api_client, user))["count"] == 3


# ---- a POS slip that prints its plan (P-125) --------------------------------------------------

SLIP = """ORNEK TEKNOLOJI
BURSA
05/10/2026 14:20
KARTSIZ SATIŞ
(3 TAKSİT)
TOPLAM 30.000,00 TL
(3 x 10.300,00 TL)
ONAY KODU:123456
"""


async def test_a_slip_plan_is_read_and_its_financing_cost_kept(
    api_client: AsyncClient, api_app: FastAPI, provider: FakeProvider
) -> None:
    """The model saw no count; the slip prints 3 x 10.300,00 on a total of 30.000,00: the review
    gets "3 taksit" pre-filled and the plan charges what the bank charges (P-075)."""
    provider.add(
        SLIP,
        RawReceiptExtraction(
            merchant_raw="ORNEK TEKNOLOJI",
            date="05/10/2026",
            time="14:20",
            total="30.000,00",
            payment_method="CARD",
            installment_count=None,
            items=[],
        ),
    )
    provider.add_category("ORNEK TEKNOLOJI", CategoryKey.TECHNOLOGY)
    user = await new_account(api_client, consent=True)
    response = await api_client.post(
        "/api/v1/extract/receipt",
        json={"masked_text": SLIP, "capture_date": "2026-10-05", "source": "CAMERA"},
        headers=user.headers,
    )
    assert response.status_code == 200, response.text
    read = response.json()
    assert read["extraction"]["installment_count"] == 3
    assert read["extraction"]["installment_amount"] == "10300.00"
    assert read["extraction"]["installment_total_payable"] == "30900.00"

    made = await confirm(
        api_client,
        user,
        read["observation_id"],
        merchant_display="Ornek Teknoloji",
        date="2026-10-05",
        time=None,
        total_minor=3_000_000,
        category_key="TECHNOLOGY",
        items=[],
        installment_count=3,
    )

    assert made.status_code == 201, made.text
    purchase = made.json()
    assert purchase["total_minor"] == 3_000_000  # the spending is the price
    assert purchase["plan"]["total_payable_minor"] == 3_090_000
    assert [p["amount_minor"] for p in purchase["plan"]["payments"]] == [1_030_000] * 3
