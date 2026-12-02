"""A receipt captured again (real-data finding, 2026-12-02).

An interrupted review left an orphan PENDING_REVIEW row, and the same receipt photographed twice
became two purchases. Now: the older copy that is still pending is replaced by the new one, and a
copy that is already a purchase is reported (`duplicate_of_transaction_id`) so the review screen
can warn. Nothing is blocked: two different receipts can look the same.
"""

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.ai.providers.fake import FakeProvider
from tests.auth_helpers import fetch_all
from tests.p07_helpers import (
    FIXTURE_DIR,
    Account,
    confirm,
    extract_receipt,
    new_account,
)


@pytest.fixture(autouse=True)
def provider(api_app: FastAPI) -> FakeProvider:
    fake = FakeProvider.from_directory(FIXTURE_DIR)
    api_app.state.ai_provider = fake
    return fake


async def statuses(app: FastAPI, account: Account) -> list[str]:
    rows = await fetch_all(
        app,
        "SELECT status FROM observations WHERE user_id = :u ORDER BY created_at, id",
        u=account.user_id,
    )
    return [row[0] for row in rows]


async def test_capturing_the_same_receipt_again_replaces_the_pending_copy(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    account = await new_account(api_client, consent=True)

    first = await extract_receipt(api_client, account)
    second = await extract_receipt(api_client, account)

    assert first["observation_id"] != second["observation_id"]
    assert second["duplicate_of_transaction_id"] is None
    assert await statuses(api_app, account) == ["REJECTED", "PENDING_REVIEW"]
    pending = await api_client.get("/api/v1/observations", headers=account.headers)
    assert [row["id"] for row in pending.json()] == [second["observation_id"]]


async def test_a_receipt_that_is_already_a_purchase_is_reported_not_blocked(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    account = await new_account(api_client, consent=True)
    first = await extract_receipt(api_client, account)
    saved = await confirm(api_client, account, first["observation_id"])
    assert saved.status_code == 201, saved.text

    again = await extract_receipt(api_client, account)

    assert again["duplicate_of_transaction_id"] == saved.json()["id"]
    assert await statuses(api_app, account) == ["CONFIRMED", "PENDING_REVIEW"]
    # The warning does not block: the second copy can still be saved on purpose.
    second_save = await confirm(api_client, account, again["observation_id"])
    assert second_save.status_code == 201


async def test_another_users_identical_receipt_is_not_a_duplicate(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    mine = await new_account(api_client, consent=True)
    theirs = await new_account(api_client, consent=True)
    saved = await confirm(
        api_client, mine, (await extract_receipt(api_client, mine))["observation_id"]
    )
    assert saved.status_code == 201

    other = await extract_receipt(api_client, theirs)

    assert other["duplicate_of_transaction_id"] is None
    assert await statuses(api_app, mine) == ["CONFIRMED"]
    assert await statuses(api_app, theirs) == ["PENDING_REVIEW"]


async def test_a_different_receipt_does_not_replace_the_pending_one(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    account = await new_account(api_client, consent=True)

    await extract_receipt(api_client, account, "01_migros")
    await extract_receipt(api_client, account, "02_bim")

    assert await statuses(api_app, account) == ["PENDING_REVIEW", "PENDING_REVIEW"]
