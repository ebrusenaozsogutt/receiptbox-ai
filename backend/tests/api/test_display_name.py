"""The optional first name (D-025): set at registration, returned by GET /me, editable with
PATCH /me, trimmed, limited to 40 characters, never part of anything sent to the AI."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from tests.auth_helpers import bearer, fetch_all, register, register_ok

ME = "/api/v1/me"


async def me(client: AsyncClient, tokens: dict) -> dict:
    return (await client.get(ME, headers=bearer(tokens["access_token"]))).json()


async def test_a_name_given_at_registration_comes_back_from_me(api_client: AsyncClient) -> None:
    response = await register(api_client, display_name="  Ebru   Nur ")
    assert response.status_code == 201

    assert (await me(api_client, response.json()))["display_name"] == "Ebru Nur"


async def test_without_a_name_it_is_null_not_an_empty_string(api_client: AsyncClient) -> None:
    tokens = await register_ok(api_client)
    assert (await me(api_client, tokens))["display_name"] is None

    blank = await register(api_client, display_name="   ")
    assert blank.status_code == 201
    assert (await me(api_client, blank.json()))["display_name"] is None


async def test_a_name_over_40_characters_is_a_422_at_registration(
    api_client: AsyncClient, api_app: FastAPI
) -> None:
    response = await register(api_client, display_name="A" * 41, email="long@example.test")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_DISPLAY_NAME"
    assert await fetch_all(api_app, "SELECT id FROM users WHERE email = 'long@example.test'") == []
    assert (await register(api_client, display_name="A" * 40)).status_code == 201


async def test_the_name_can_be_changed_and_removed(api_client: AsyncClient) -> None:
    tokens = await register_ok(api_client)
    headers = bearer(tokens["access_token"])

    changed = await api_client.patch(ME, json={"display_name": " Ayşe "}, headers=headers)
    assert changed.status_code == 200
    assert changed.json()["display_name"] == "Ayşe"
    assert (await me(api_client, tokens))["display_name"] == "Ayşe"

    for empty in ("", "  ", None):
        await api_client.patch(ME, json={"display_name": "Ayşe"}, headers=headers)
        removed = await api_client.patch(ME, json={"display_name": empty}, headers=headers)
        assert removed.status_code == 200
        assert removed.json()["display_name"] is None


async def test_a_too_long_name_is_refused_and_the_old_one_stays(api_client: AsyncClient) -> None:
    tokens = await register_ok(api_client)
    headers = bearer(tokens["access_token"])
    await api_client.patch(ME, json={"display_name": "Ayşe"}, headers=headers)

    response = await api_client.patch(ME, json={"display_name": "B" * 41}, headers=headers)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_DISPLAY_NAME"
    assert (await me(api_client, tokens))["display_name"] == "Ayşe"


async def test_a_name_belongs_to_one_user_only(api_client: AsyncClient) -> None:
    first = await register_ok(api_client)
    second = await register_ok(api_client)

    await api_client.patch(
        ME, json={"display_name": "Birinci"}, headers=bearer(first["access_token"])
    )

    assert (await me(api_client, first))["display_name"] == "Birinci"
    assert (await me(api_client, second))["display_name"] is None


async def test_patch_me_needs_a_token(api_client: AsyncClient) -> None:
    response = await api_client.patch(ME, json={"display_name": "X"})

    assert response.status_code == 401


@pytest.mark.parametrize("body", [{}, {"display_name": 5}, {"display_name": "A" * 201}])
async def test_a_malformed_patch_is_a_validation_error(body: dict, api_client: AsyncClient) -> None:
    tokens = await register_ok(api_client)

    response = await api_client.patch(ME, json=body, headers=bearer(tokens["access_token"]))

    assert response.status_code == 422


def test_the_name_never_reaches_the_ai_layer() -> None:
    """Personal data stays out of every prompt and provider (spec 15, invariant 8)."""
    ai_dir = Path(__file__).parents[2] / "app" / "ai"
    offenders = [
        path.name
        for path in ai_dir.rglob("*")
        if path.is_file()
        and path.suffix in {".py", ".md"}
        and "display_name" in path.read_text(encoding="utf-8")
    ]
    assert offenders == []
