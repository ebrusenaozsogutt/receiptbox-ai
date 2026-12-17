"""One owner with a row behind every id the API accepts, and a snapshot of everything they own."""

import uuid
from dataclasses import dataclass, field
from datetime import date, time, timedelta
from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from app.ai.providers.fake import FakeProvider
from app.models.base import Base
from app.services.transaction_service import business_today
from tests.auth_helpers import fetch_all
from tests.p07_helpers import FIXTURE_DIR, PNG, Account, confirm, new_account, upload_files
from tests.p09_helpers import (
    BANK_FIXTURES,
    confirm_receipt,
    insert_bank_row,
    insert_receipt,
    save_rows,
)

API = "/api/v1"

# Reached through a parent row that carries user_id.
OWNED_THROUGH = {
    "receipt_items": "observation_id IN (SELECT id FROM observations WHERE user_id = :u)",
    "installment_plans": "transaction_id IN (SELECT id FROM transactions WHERE user_id = :u)",
    "installment_payments": "plan_id IN (SELECT p.id FROM installment_plans p "
    "JOIN transactions t ON t.id = p.transaction_id WHERE t.user_id = :u)",
    "warranties": "product_id IN (SELECT id FROM products WHERE user_id = :u)",
    "return_windows": "product_id IN (SELECT id FROM products WHERE user_id = :u)",
    "users": "id = :u",
}
# Reference data and the server's request counter: they belong to nobody.
SHARED_TABLES = {"categories", "merchants", "ai_daily_requests"}


@dataclass
class Owner:
    account: Account
    ids: dict[str, str] = field(default_factory=dict)


def fixture_provider(app: FastAPI) -> FakeProvider:
    """The fake AI that knows the receipts and bank screens in tests/fixtures."""
    provider = FakeProvider.from_directory(FIXTURE_DIR)
    provider._bank_answers = FakeProvider.from_directory(BANK_FIXTURES)._bank_answers
    app.state.ai_provider = provider
    return provider


def today() -> date:
    return business_today()


async def call(client: AsyncClient, user: Account, method: str, path: str, **kwargs: Any) -> Any:
    """A set-up request that has to work."""
    response = await client.request(method, API + path, headers=user.headers, **kwargs)
    assert response.status_code < 300, f"{method} {path}: {response.status_code} {response.text}"
    return response.json() if response.content else None


async def purchase(client: AsyncClient, user: Account, merchant: str, total: int, **extra: Any):  # noqa: ANN201
    body = {
        "merchant_display": merchant,
        "date": today().isoformat(),
        "total_minor": total,
        "category_key": "TECHNOLOGY",
        "channel": "ONLINE",
        **extra,
    }
    return await call(client, user, "POST", "/transactions", json=body)


async def build_owner(client: AsyncClient, app: FastAPI) -> Owner:
    user = await new_account(client, consent=True)
    ids: dict[str, str] = {}
    day = date(2026, 11, 14)

    # A purchase without a product, and one with a product, its reminders and a document.
    ids["transaction"] = (await purchase(client, user, "Gizli Elektronik", 1_234_567))["id"]
    bought = await purchase(client, user, "Gizli Ayakkabi", 345_600)
    ids["product_transaction"] = bought["id"]
    product = await call(
        client,
        user,
        "POST",
        "/products",
        json={"transaction_id": bought["id"], "name": "Gizli Bot"},
    )
    ids["product"] = product["id"]
    upcoming = await call(client, user, "GET", "/reminders/upcoming", params={"days": 60})
    ids["reminder"] = upcoming["items"][0]["id"]
    document = await call(
        client,
        user,
        "POST",
        "/documents",
        files=upload_files(PNG, "gizli.png", "image/png"),
        data={"type": "WARRANTY", "product_id": product["id"]},
    )
    ids["document"] = document["id"]

    # An installment plan.
    planned = await purchase(client, user, "Gizli Mobilya", 600_000, installment_count=6)
    ids["plan_transaction"] = planned["id"]
    rows = await fetch_all(
        app,
        "SELECT id FROM installment_plans WHERE transaction_id = :t",
        t=uuid.UUID(planned["id"]),
    )
    ids["plan"] = str(rows[0][0])

    # A bank row merged with its receipt (it has a line), which can be taken apart.
    ids["merged_bank_row"] = await insert_bank_row(
        app, user, merchant_raw="GIZLI MARKET", amount_minor=27_030, day=day, at=time(18, 28)
    )
    saved = await save_rows(client, user, [ids["merged_bank_row"]])
    ids["merged_transaction"] = saved["created"][0]["id"]
    ids["merged_receipt"] = await insert_receipt(
        app, user, merchant_raw="Gizli Market", amount_minor=27_030, day=day, at=time(18, 27)
    )
    merged = await confirm(
        client,
        user,
        ids["merged_receipt"],
        merchant_display="Gizli Market",
        date=day.isoformat(),
        time="18:27:00",
    )
    assert merged.json()["outcome"] == "MERGED", merged.text
    items = await fetch_all(
        app,
        "SELECT id FROM receipt_items WHERE observation_id = :o",
        o=uuid.UUID(ids["merged_receipt"]),
    )
    ids["receipt_item"] = str(items[0][0])

    # A match that waits for an answer.
    bank_row = await insert_bank_row(
        app, user, merchant_raw="GIZLI KAHVE", amount_minor=9_510, day=day
    )
    await save_rows(client, user, [bank_row])
    receipt = await insert_receipt(
        app, user, merchant_raw="Gizli Kahve", amount_minor=9_510, day=day + timedelta(days=1)
    )
    asked = await confirm_receipt(
        client, user, receipt, merchant="Gizli Kahve", day="2026-11-15", total_minor=9_510
    )
    assert asked.status_code == 202, asked.text
    ids["match"] = asked.json()["matches"][0]["id"]

    # Records waiting for a review: a receipt and a refund of the bank.
    ids["observation"] = await insert_receipt(
        app, user, merchant_raw="Gizli Firin", amount_minor=4_321, day=day
    )
    ids["credit_row"] = await insert_bank_row(
        app, user, merchant_raw="GIZLI IADE", amount_minor=1_111, day=today(), direction="CREDIT"
    )

    limit = {"category_key": "GROCERY", "monthly_limit_minor": 500_000}
    await call(client, user, "PUT", "/budgets", json=limit)
    merchants = await fetch_all(
        app,
        "SELECT merchant_id FROM transactions "
        "WHERE user_id = :u AND merchant_id IS NOT NULL LIMIT 1",
        u=user.user_id,
    )
    ids["merchant"] = str(merchants[0][0])
    return Owner(user, ids)


def owned_rows_sql(table: str) -> str | None:
    """The rows of one user in a table, None for shared tables. An unknown table fails the test."""
    if table in SHARED_TABLES:
        return None
    if table in OWNED_THROUGH:
        where = OWNED_THROUGH[table]
    else:
        assert "user_id" in Base.metadata.tables[table].columns, f"who owns the rows of {table}?"
        where = "user_id = :u"
    return f"SELECT to_jsonb(x)::text FROM {table} x WHERE {where} ORDER BY 1"  # noqa: S608


async def snapshot(app: FastAPI, user: Account) -> dict[str, list[tuple]]:
    """Every row the user owns in every table."""
    rows = {}
    for table in Base.metadata.tables:
        sql = owned_rows_sql(table)
        if sql is not None:
            rows[table] = await fetch_all(app, sql, u=user.user_id)
    return rows
