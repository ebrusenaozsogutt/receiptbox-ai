"""P16: what the server writes to its logs holds no personal data (spec 15.2): no e-mail,
password or token, no text of a receipt or bank screen, no shop, product, question or amount.

The log lines are read as the server prints them. The crash test runs a real uvicorn server,
because uvicorn itself prints the traceback of an unexpected error, and its message can hold the
values of the failed SQL statement.
"""

import asyncio
import io
import logging
from collections.abc import Iterator

import httpx
import pytest
import uvicorn
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from uvicorn.logging import DefaultFormatter

from app.core.logging import JsonFormatter
from tests.auth_helpers import PASSWORD, login, new_email, refresh, register
from tests.p07_helpers import new_account
from tests.security.test_isolation_all_routes import (
    COLLECTIONS,
    ID_ROUTES,
    OWN_WRITES,
    fill,
    other_user,
)
from tests.security.world import API, build_owner, fixture_provider

SERVER_LOGGERS = {"receiptbox": JsonFormatter(), "uvicorn": DefaultFormatter("%(message)s")}


@pytest.fixture
def printed() -> Iterator[io.StringIO]:
    """Everything the server prints: our JSON lines, uvicorn's lines, and any library warning."""
    stream = io.StringIO()
    added = []
    for name, formatter in (*SERVER_LOGGERS.items(), ("", logging.Formatter())):
        handler = logging.StreamHandler(stream)
        handler.setFormatter(formatter)
        if not name:
            handler.setLevel(logging.WARNING)  # Python's default for every other library
        logging.getLogger(name).addHandler(handler)
        added.append((name, handler))
    yield stream
    for name, handler in added:
        logging.getLogger(name).removeHandler(handler)


async def test_using_every_endpoint_logs_no_personal_data(
    api_client: AsyncClient, api_app: FastAPI, printed: io.StringIO
) -> None:
    provider = fixture_provider(api_app)
    secrets = [PASSWORD, "Wrong-password-1"]

    # Accounts: a good and a bad sign-in, a used token, a duplicate registration.
    email = new_email("gizli")
    first = (await register(api_client, email=email, display_name="Zeynep")).json()
    second = (await login(api_client, email)).json()
    await login(api_client, email, "Wrong-password-1")
    await register(api_client, email=email)
    third = (await refresh(api_client, first["refresh_token"])).json()
    await refresh(api_client, first["refresh_token"])  # reuse
    secrets += [email, "Zeynep"]
    for tokens in (first, second, third):
        secrets += [tokens["access_token"], tokens["refresh_token"]]

    # Every read and every route with an id, as the owner and as a stranger (404).
    owner = await build_owner(api_client, api_app)
    stranger, own = await other_user(api_client, api_app)
    for route, (id_name, request) in ID_ROUTES.items():
        kwargs = request(owner.ids) if callable(request) else request
        for user in (stranger, owner.account):
            await api_client.request(
                route[0], fill(route, owner.ids[id_name]), headers=user.headers, **kwargs
            )
    for route, params in COLLECTIONS.items():
        await api_client.get(API + route[1], params=params, headers=owner.account.headers)

    # A document opened with its token in the query string.
    uploaded = await api_client.post(
        f"{API}/documents",
        files={"file": ("gizli-fatura.pdf", b"%PDF-1.4\nGIZLI ICERIK", "application/pdf")},
        headers=stranger.headers,
    )
    document = uploaded.json()["id"]
    opened = await api_client.post(
        f"{API}/documents/{document}/access-token", headers=stranger.headers
    )
    token = opened.json()["token"]
    content = await api_client.get(f"{API}/documents/{document}/content", params={"token": token})
    assert content.status_code == 200
    secrets += [token, "gizli-fatura", "GIZLI ICERIK"]

    # A text the AI cannot read, an invalid body, an assistant question with a tool call.
    unreadable = {
        "masked_text": "GIZLI MARKET\nTOPLAM 1.234,56",
        "capture_date": "2026-11-18",
        "source": "GALLERY",
    }
    failed = await api_client.post(
        f"{API}/extract/receipt", json=unreadable, headers=stranger.headers
    )
    assert failed.status_code == 502
    invalid = await api_client.post(
        f"{API}/transactions", json={"merchant_display": "GIZLI"}, headers=stranger.headers
    )
    assert invalid.status_code == 422
    provider.script_assistant(
        {"tool": "search_products", "args": {"query": "Gizli Bot"}},
        {"answer": "Gizli Bot için bir kaydın yok."},
    )
    provider.script_assistant({"answer": "Kayıtlarında bununla ilgili bilgi bulamadım."})
    asked = await api_client.post(
        f"{API}/assistant/chat", json={"message": "Gizli Bot nerede?"}, headers=stranger.headers
    )
    assert asked.status_code == 200

    # Every write (the receipt and bank fixtures among them); the account is deleted last.
    for route, request in OWN_WRITES.items():
        kwargs = request(own) if callable(request) else request
        await api_client.request(
            route[0], fill(route, "GROCERY"), headers=stranger.headers, **kwargs
        )

    logged = printed.getvalue()
    for user in (owner.account, stranger):
        secrets += [user.email, user.headers["Authorization"].removeprefix("Bearer ")]
    for path in ("/extract/receipt", "/extract/bank-screenshot"):
        lines = OWN_WRITES[("POST", path)]["json"]["masked_text"].splitlines()
        secrets += [line.strip() for line in lines if len(line.strip()) > 5]
    secrets += ["1.234,56", "1234567", "12.345,67", "345600", "27030", "270,30"]
    found = [s for s in secrets if s.casefold() in logged.casefold()]
    assert found == []
    # Names of the test data, whatever the upper and lower case.
    for word in ("gizli", "baska", "migros", "@example"):
        assert word not in logged.casefold(), word
    # The log was really on.
    for event in ("request", "ai_call", "refresh_token_reuse_detected", "extraction_failed"):
        assert f'"event": "{event}"' in logged


async def test_an_unexpected_error_logs_its_place_but_not_its_values(
    api_app: FastAPI, api_client: AsyncClient, printed: io.StringIO
) -> None:
    account = await new_account(api_client)

    @api_app.get("/crash-in-sql")
    async def crash_in_sql() -> None:
        async with api_app.state.session_factory() as session:
            await session.execute(
                text("INSERT INTO users (email, password_hash) VALUES (:e, :p)"),
                {"e": account.email, "p": "gizli-hash"},
            )

    @api_app.get("/crash")
    async def crash() -> None:
        raise ValueError("GIZLI MARKET 1.234,56")

    server = uvicorn.Server(uvicorn.Config(api_app, port=0, log_config=None, lifespan="off"))
    serving = asyncio.create_task(server.serve())
    try:
        while not server.started:  # noqa: ASYNC110 (uvicorn has no event for it)
            await asyncio.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}") as http:
            answers = [await http.get("/crash-in-sql"), await http.get("/crash")]
    finally:
        server.should_exit = True
        await serving

    logged = printed.getvalue()
    for response in answers:
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "INTERNAL_ERROR"
        assert "gizli" not in response.text.casefold()
    assert account.email not in logged
    assert "gizli" not in logged.casefold()
    assert "1.234,56" not in logged
    # Still enough to find the bug: the type, the path and the line of our code.
    assert '"error_type": "IntegrityError"' in logged
    assert '"error_type": "ValueError"' in logged
    assert '"path": "/crash"' in logged
    assert '"error_at": "test_log_audit.py:' in logged
