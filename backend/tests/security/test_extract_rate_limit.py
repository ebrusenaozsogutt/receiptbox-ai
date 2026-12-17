"""P16: the 20-per-minute limit (spec 15.2) holds for every /extract/* route, and they share it."""

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from tests.p07_helpers import new_account
from tests.security.test_isolation_all_routes import OWN_WRITES, ROUTES
from tests.security.world import API, fixture_provider

EXTRACT_ROUTES = sorted(route for route in ROUTES if route[1].startswith("/extract/"))


@pytest.mark.parametrize("route", EXTRACT_ROUTES, ids=lambda r: r[1])
async def test_the_21st_extraction_of_a_minute_is_refused(
    route: tuple[str, str], api_client: AsyncClient, api_app: FastAPI
) -> None:
    provider = fixture_provider(api_app)
    busy = await new_account(api_client, consent=True)
    other = await new_account(api_client, consent=True)
    for _ in range(20):
        api_app.state.extract_limiter.check(str(busy.user_id))
    url, request = API + route[1], OWN_WRITES[route]

    refused = await api_client.post(url, headers=busy.headers, **request)

    assert refused.status_code == 429
    assert refused.json()["error"]["code"] == "RATE_LIMITED"
    assert int(refused.headers["Retry-After"]) >= 1
    assert provider.calls == provider.bank_calls == provider.classify_calls == 0  # no quota used
    assert (await api_client.post(url, headers=other.headers, **request)).status_code == 200
