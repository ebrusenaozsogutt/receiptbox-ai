"""P16: no endpoint gives a user access to another user's data (spec 15.2).

The list of endpoints comes from the app's OpenAPI document, so a new endpoint (or a new id in a
request body) fails the `test_every_...` tests below until it is added to one of the tables here:

- ID_ROUTES: an id in the path. As user B with user A's id -> the 404 of an id that does not
  exist, and nothing of A changes. The same request as A works, which proves the id is real.
- BODY_IDS: an id of A inside B's request body -> 404, nothing changes.
- COLLECTIONS: GET without an id. B's answer is the same before and after A has data.
- OWN_WRITES: writes without an id. B uses them all; nothing of A changes.
"""

import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.main import app as default_app
from app.models.base import Base
from tests.api.test_extract_einvoice import body as einvoice_body
from tests.p07_helpers import PNG, Account, confirm_body, fixture_text, new_account, stored_files
from tests.p07_helpers import upload_files as files
from tests.p09_helpers import bank_text, insert_bank_row, insert_receipt
from tests.security.world import (
    API,
    Owner,
    build_owner,
    fixture_provider,
    owned_rows_sql,
    purchase,
    snapshot,
    today,
)

SPEC = default_app.openapi()
Route = tuple[str, str]
ROUTES: dict[Route, dict[str, Any]] = {
    (method.upper(), path.removeprefix(API)): operation
    for path, operations in SPEC["paths"].items()
    for method, operation in operations.items()
}

# No access token: they are the way to get one, or carry their own (content, checked below).
PUBLIC = {
    ("GET", "/health"),
    ("POST", "/auth/register"),
    ("POST", "/auth/login"),
    ("POST", "/auth/refresh"),
    ("POST", "/auth/logout"),
    ("GET", "/documents/{document_id}/content"),
}

TODAY = today().isoformat()
LATER = (today() + timedelta(days=100)).isoformat()
PURCHASE = {
    "merchant_display": "Baska Dukkan",
    "date": TODAY,
    "total_minor": 5_000,
    "category_key": "OTHER",
}

# route -> (which id of the owner goes into the path, the rest of the request)
ID_ROUTES: dict[Route, tuple[str, Any]] = {
    ("GET", "/documents/{document_id}"): ("document", {}),
    ("DELETE", "/documents/{document_id}"): ("document", {}),
    ("POST", "/documents/{document_id}/access-token"): ("document", {}),
    ("GET", "/products/{product_id}"): ("product", {}),
    ("PATCH", "/products/{product_id}"): ("product", {"json": {"name": "Yeni ad"}}),
    ("DELETE", "/products/{product_id}"): ("product", {}),
    ("PUT", "/products/{product_id}/warranty"): (
        "product",
        {"json": {"end_date": LATER, "source": "USER"}},
    ),
    ("PUT", "/products/{product_id}/return-window"): (
        "product",
        {"json": {"end_date": LATER, "source": "USER"}},
    ),
    ("POST", "/transactions/{transaction_id}/refund"): (
        "transaction",
        {"json": {"amount_minor": 100, "date": TODAY}},
    ),
    ("POST", "/observations/{observation_id}/link-refund"): (
        "credit_row",
        lambda ids: {"json": {"transaction_id": ids["transaction"]}},
    ),
    ("POST", "/reminders/{reminder_id}/dismiss"): ("reminder", {}),
    ("POST", "/observations/{observation_id}/confirm"): ("observation", {"json": confirm_body()}),
    ("POST", "/observations/{observation_id}/reject"): ("observation", {}),
    ("GET", "/transactions/{transaction_id}"): ("transaction", {}),
    ("PATCH", "/transactions/{transaction_id}"): ("transaction", {"json": {"note": "yeni not"}}),
    ("DELETE", "/transactions/{transaction_id}"): ("transaction", {}),
    ("POST", "/transactions/{transaction_id}/unmerge"): (
        "merged_transaction",
        lambda ids: {"json": {"observation_id": ids["merged_receipt"]}},
    ),
    ("POST", "/matches/{decision_id}/accept"): ("match", {}),
    ("POST", "/matches/{decision_id}/reject"): ("match", {}),
    ("PUT", "/transactions/{transaction_id}/installment-plan"): (
        "transaction",
        {"json": {"count": 3}},
    ),
    ("PATCH", "/installment-plans/{plan_id}"): ("plan", {"json": {"status": "CANCELLED"}}),
}

PERIODS = {"a_from": "2026-11-01", "a_to": TODAY, "b_from": "2026-10-01", "b_to": "2026-10-31"}
COLLECTIONS: dict[Route, dict[str, str]] = {
    ("GET", "/me"): {},
    ("GET", "/products"): {},
    ("GET", "/products/suggestions"): {},
    ("GET", "/refunds/suggestions"): {},
    ("GET", "/reminders/upcoming"): {"days": "366"},
    ("GET", "/observations"): {},
    ("GET", "/transactions"): {},
    ("GET", "/matches"): {},
    ("GET", "/installments/schedule"): {},
    ("GET", "/analytics/home"): {},
    ("GET", "/analytics/spending"): {"from": "2026-11-01", "to": TODAY, "group_by": "merchant"},
    ("GET", "/analytics/compare"): PERIODS,
    ("GET", "/analytics/compare/commentary"): PERIODS,
    ("GET", "/analytics/year"): {"year": TODAY[:4]},
    ("GET", "/budgets"): {},
}

# In this order: the account is deleted last.
OWN_WRITES: dict[Route, Any] = {
    ("PATCH", "/me"): {"json": {"display_name": "Baska"}},
    ("PUT", "/me/ai-consent"): {"json": {"ai_consent": True}},
    ("POST", "/extract/receipt"): {
        "json": {
            "masked_text": fixture_text("01_migros"),
            "capture_date": "2026-11-18",
            "source": "GALLERY",
        }
    },
    ("POST", "/extract/einvoice-qr"): {"json": einvoice_body()},
    ("POST", "/extract/bank-screenshot"): {
        "json": {
            "masked_text": bank_text("garanti_list_2"),
            "bank_hint": "garanti",
            "capture_date": "2026-11-21",
        }
    },
    ("POST", "/documents"): {"files": files(PNG), "data": {"type": "INVOICE"}},
    ("POST", "/transactions"): {"json": PURCHASE},
    ("POST", "/products"): {"json": {"name": "Baska urun", "category_key": "OTHER"}},
    ("POST", "/products/suggestions/dismiss"): lambda own: {"json": {"transaction_id": own["tx"]}},
    ("POST", "/observations/confirm-batch"): lambda own: {"json": {"ids": [own["row"]]}},
    ("PUT", "/budgets"): {"json": {"category_key": "GROCERY", "monthly_limit_minor": 1_000}},
    # The "id" is one of the 13 fixed categories: the owner has a budget for the same one.
    ("DELETE", "/budgets/{category_key}"): {},
    ("POST", "/assistant/chat"): {"json": {"message": "Bu ay ne kadar harcadım?"}},
    ("DELETE", "/assistant/history"): {},
    ("DELETE", "/me"): {},
}

# (route, field) -> B's path id and body with A's id in that field
BODY_IDS: dict[tuple[Route, str], Any] = {
    (("POST", "/documents"), "transaction_id"): lambda a, b: {
        "files": files(PNG),
        "data": {"transaction_id": a["transaction"]},
    },
    (("POST", "/documents"), "product_id"): lambda a, b: {
        "files": files(PNG),
        "data": {"product_id": a["product"]},
    },
    (("POST", "/products"), "transaction_id"): lambda a, b: {
        "json": {"transaction_id": a["transaction"], "name": "Benim"}
    },
    (("POST", "/products"), "receipt_item_id"): lambda a, b: {
        "json": {
            "transaction_id": b["tx"],
            "receipt_item_id": a["receipt_item"],
            "name": "Benim",
        }
    },
    (("POST", "/products/suggestions/dismiss"), "transaction_id"): lambda a, b: {
        "json": {"transaction_id": a["transaction"]}
    },
    (("POST", "/products/suggestions/dismiss"), "receipt_item_id"): lambda a, b: {
        "json": {"transaction_id": b["tx"], "receipt_item_id": a["receipt_item"]}
    },
    (("POST", "/transactions/{transaction_id}/refund"), "product_id"): lambda a, b: {
        "path": b["tx"],
        "json": {"amount_minor": 100, "date": TODAY, "product_id": a["product"]},
    },
    (("POST", "/observations/{observation_id}/link-refund"), "transaction_id"): lambda a, b: {
        "path": b["credit"],
        "json": {"transaction_id": a["transaction"]},
    },
    (("POST", "/transactions/{transaction_id}/unmerge"), "observation_id"): lambda a, b: {
        "path": b["tx"],
        "json": {"observation_id": a["merged_receipt"]},
    },
    (("POST", "/observations/confirm-batch"), "ids"): lambda a, b: {
        "json": {"ids": [a["observation"]]}
    },
}


def fill(route: Route, value: str) -> str:
    """The path with its one parameter filled in."""
    path = route[1]
    if "{" not in path:
        return API + path
    return API + path[: path.index("{")] + value + path[path.index("}") + 1 :]


def name_of(route: Route) -> str:
    return " ".join(route)


def ids_in_body(operation: dict[str, Any]) -> set[str]:
    """Names of the fields of a request body that hold ids, also in nested objects."""
    found: set[str] = set()

    def walk(schema: dict[str, Any]) -> None:
        if "$ref" in schema:
            walk(SPEC["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]])
        for part in (*schema.get("anyOf", []), *schema.get("allOf", [])):
            walk(part)
        if "items" in schema:
            walk(schema["items"])
        for field, value in schema.get("properties", {}).items():
            if field.endswith("_id") or field == "ids":
                found.add(field)
            walk(value)

    for content in operation.get("requestBody", {}).get("content", {}).values():
        walk(content["schema"])
    return found


async def other_user(client: AsyncClient, app: FastAPI) -> tuple[Account, dict[str, str]]:
    """User B, with a purchase and two bank rows of their own."""
    user = await new_account(client, consent=True)
    own = {"tx": (await purchase(client, user, "Baska Teknoloji", 2_000_000))["id"]}
    for name, direction in (("row", "DEBIT"), ("credit", "CREDIT")):
        own[name] = await insert_bank_row(
            app,
            user,
            merchant_raw="BASKA",
            amount_minor=100,
            day=today(),
            direction=direction,
        )
    return user, own


# ---- the tables above are complete ------------------------------------------------------------


def test_every_route_is_covered() -> None:
    covered = [*PUBLIC, *ID_ROUTES, *COLLECTIONS, *OWN_WRITES]
    assert len(covered) == len(set(covered))
    assert set(covered) == set(ROUTES)


def test_every_id_in_a_request_body_is_covered() -> None:
    in_bodies = {(route, f) for route, op in ROUTES.items() for f in ids_in_body(op)}
    assert in_bodies == set(BODY_IDS)


def test_every_id_in_a_query_is_covered() -> None:
    in_queries = {
        (name_of(route), p["name"])
        for route, op in ROUTES.items()
        for p in op.get("parameters", [])
        if p["in"] == "query" and p["name"].endswith("_id")
    }
    assert in_queries == {("GET /transactions", "merchant_id")}


def test_every_table_is_in_the_snapshot_or_shared() -> None:
    for table in Base.metadata.tables:
        owned_rows_sql(table)  # fails for a table it does not know


# ---- without a token --------------------------------------------------------------------------


@pytest.mark.parametrize("route", sorted(set(ROUTES) - PUBLIC), ids=name_of)
async def test_without_a_token_it_is_401(route: Route, client: AsyncClient) -> None:
    value = "GROCERY" if "category_key" in route[1] else str(uuid.uuid4())

    response = await client.request(route[0], fill(route, value))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_INVALID_TOKEN"


# ---- ids in the path --------------------------------------------------------------------------


@pytest.mark.parametrize("route", ID_ROUTES, ids=name_of)
async def test_another_users_id_is_like_an_id_that_does_not_exist(
    route: Route, api_client: AsyncClient, api_app: FastAPI
) -> None:
    owner = await build_owner(api_client, api_app)
    stranger, _ = await other_user(api_client, api_app)
    id_name, request = ID_ROUTES[route]
    kwargs = request(owner.ids) if callable(request) else request
    url = fill(route, owner.ids[id_name])
    before = await snapshot(api_app, owner.account)

    foreign = await api_client.request(route[0], url, headers=stranger.headers, **kwargs)
    unknown = await api_client.request(
        route[0], fill(route, str(uuid.uuid4())), headers=stranger.headers, **kwargs
    )

    assert foreign.status_code == 404, foreign.text
    assert foreign.json()["error"]["code"] == "NOT_FOUND"
    assert foreign.content == unknown.content  # no hint that the id exists
    assert await snapshot(api_app, owner.account) == before

    # The id and the body were right: the owner's own request works.
    own = await api_client.request(route[0], url, headers=owner.account.headers, **kwargs)
    assert own.status_code < 300, own.text


async def test_the_content_of_another_users_document(
    api_client: AsyncClient, api_app: FastAPI, storage_root: Path
) -> None:
    owner = await build_owner(api_client, api_app)
    stranger, _ = await other_user(api_client, api_app)
    mine = await api_client.post(
        f"{API}/documents", files=files(PNG), data={"type": "INVOICE"}, headers=stranger.headers
    )
    token = await api_client.post(
        f"{API}/documents/{mine.json()['id']}/access-token", headers=stranger.headers
    )
    url = f"{API}/documents/{owner.ids['document']}/content"

    with_own_token = await api_client.get(url, params={"token": token.json()["token"]})
    with_login_only = await api_client.get(url, headers=stranger.headers)

    assert with_own_token.status_code == 401
    assert with_login_only.status_code == 422  # the token is required, a login is not enough


# ---- ids in the body and the query ------------------------------------------------------------


@pytest.mark.parametrize("case", BODY_IDS, ids=lambda c: f"{name_of(c[0])} {c[1]}")
async def test_another_users_id_in_the_body(
    case: tuple[Route, str], api_client: AsyncClient, api_app: FastAPI
) -> None:
    route, _ = case
    owner = await build_owner(api_client, api_app)
    stranger, own = await other_user(api_client, api_app)
    kwargs = BODY_IDS[case](owner.ids, own)
    url = fill(route, kwargs.pop("path", ""))
    before = await snapshot(api_app, owner.account), await snapshot(api_app, stranger)

    response = await api_client.request(route[0], url, headers=stranger.headers, **kwargs)

    assert response.status_code == 404, response.text
    assert (await snapshot(api_app, owner.account), await snapshot(api_app, stranger)) == before


async def test_another_users_row_in_the_edits_of_a_batch(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    owner = await build_owner(api_client, api_app)
    stranger, own = await other_user(api_client, api_app)
    before = await snapshot(api_app, owner.account)

    await api_client.post(
        f"{API}/observations/confirm-batch",
        json={
            "ids": [own["row"]],
            "edits": {owner.ids["observation"]: {"merchant_display": "Degisti"}},
        },
        headers=stranger.headers,
    )

    assert await snapshot(api_app, owner.account) == before


async def test_filtering_by_the_shop_of_another_user(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    """Shops are shared reference data, so the id itself is no secret; the purchases are."""
    owner = await build_owner(api_client, api_app)
    stranger, _ = await other_user(api_client, api_app)
    params = {"merchant_id": owner.ids["merchant"]}

    own = await api_client.get(f"{API}/transactions", params=params, headers=owner.account.headers)
    foreign = await api_client.get(f"{API}/transactions", params=params, headers=stranger.headers)

    assert own.json()["items"]
    assert foreign.json()["items"] == []


# ---- lists, sums and writes without an id -----------------------------------------------------


async def test_lists_and_sums_do_not_change_with_another_users_data(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    fixture_provider(api_app)
    stranger, _ = await other_user(api_client, api_app)

    async def answers(user: Account) -> dict[str, Any]:
        result = {}
        for route, params in COLLECTIONS.items():
            response = await api_client.get(API + route[1], params=params, headers=user.headers)
            assert response.status_code == 200, f"{route} {response.text}"
            result[route[1]] = response.json()
        return result

    before = await answers(stranger)
    owner = await build_owner(api_client, api_app)

    assert await answers(stranger) == before
    # ... while the owner sees their data in every one of them, so the comparison means something.
    owners = await answers(owner.account)
    same = {path for path, answer in owners.items() if answer == before[path]}
    assert same <= {"/analytics/compare/commentary"}  # optional text: null for both here


async def test_writes_without_an_id_only_touch_the_callers_data(
    api_client: AsyncClient, api_app: FastAPI, storage_root: Path
) -> None:
    provider = fixture_provider(api_app)
    owner: Owner = await build_owner(api_client, api_app)
    stranger, own = await other_user(api_client, api_app)
    provider.script_assistant({"answer": "Kayıtlarında bununla ilgili bilgi bulamadım."})
    before = await snapshot(api_app, owner.account)
    files_before = stored_files(storage_root)

    for route, request in OWN_WRITES.items():
        kwargs = request(own) if callable(request) else request
        response = await api_client.request(
            route[0], fill(route, "GROCERY"), headers=stranger.headers, **kwargs
        )
        assert response.status_code < 300, f"{route} {response.status_code} {response.text}"
        assert await snapshot(api_app, owner.account) == before, route

    assert stored_files(storage_root) == files_before


async def test_the_same_receipt_of_two_users_stays_apart(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    """A pending receipt equal to another user's purchase is not merged with it."""
    owner = await build_owner(api_client, api_app)
    stranger, _ = await other_user(api_client, api_app)
    observation = await insert_receipt(
        api_app, stranger, merchant_raw="Gizli Firin", amount_minor=4_321, day=today()
    )
    before = await snapshot(api_app, owner.account)

    response = await api_client.post(
        f"{API}/observations/{observation}/confirm",
        json=confirm_body(merchant_display="Gizli Firin", total_minor=4_321, items=[]),
        headers=stranger.headers,
    )

    assert response.status_code == 201, response.text
    assert await snapshot(api_app, owner.account) == before
