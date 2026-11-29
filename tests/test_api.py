"""BrickLink API client tests (repo-specific)."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.bricklink.api import (
    BrickLinkClient,
    MarketplaceAuthError,
    MarketplaceConnectionError,
    MarketplaceNotSupportedError,
    MarketplaceRateLimitError,
    client as client_mod,
)
from custom_components.bricklink.api.oauth import sign, signature_base_string

FIXTURES = Path(__file__).parent / "fixtures"
BASE = client_mod.BASE_URL


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _client(hass: HomeAssistant) -> BrickLinkClient:
    return BrickLinkClient(
        async_get_clientsession(hass),
        consumer_key="ck",
        consumer_secret="cs",
        token_value="tv",
        token_secret="ts",
    )


def test_oauth_signature_matches_published_vector() -> None:
    """The worked example from Twitter's OAuth 1.0a documentation."""
    params = {
        "status": "Hello Ladies + Gentlemen, a signed OAuth request!",
        "include_entities": "true",
        "oauth_consumer_key": "xvz1evFS4wEEPTGEFPHBog",
        "oauth_nonce": "kYjzVBB8Y0ZFabxSWbWovY3uYSQ2pTgmZeNu2VS4cg",
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": "1318622958",
        "oauth_token": "370773112-GmHxMAgYyLbNEtIKZeRNFsMKPR9EyMZeS9weJAEb",
        "oauth_version": "1.0",
    }
    base = signature_base_string(
        "POST", "https://api.twitter.com/1.1/statuses/update.json", params
    )
    signature = sign(
        base,
        "kAcSOqF21Fu85e7zjz7ZN2U4ZRhfV3WpwPAoE3Z7kBw",
        "LswwdoUaIvS8ltyTt5jkRh4J50vUPVVHtR2YPi5kE",
    )
    assert signature == "hCtSmYh+iHYCEqBWrE7C7hYmtUk="


async def test_store_orders(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(re.compile(f"{BASE}/orders.*"), json=_load("orders_in.json"))
    orders = await _client(hass).async_get_store_orders(["PAID", "PACKED"])

    assert [o.order_id for o in orders] == ["90000001", "90000002"]  # COMPLETED dropped
    first = orders[0]
    assert first.status == "PAID"
    assert (first.lots, first.pieces) == (3, 12)
    assert first.subtotal == Decimal("10.5000")
    assert first.currency == "USD"
    assert first.date_ordered is not None and first.date_ordered.tzinfo is not None
    assert not hasattr(first, "buyer_name")

    _, url, _, headers = aioclient_mock.mock_calls[0]
    assert url.query["direction"] == "in"
    assert url.query["filed"] == "false"
    assert url.query["status"] == "PACKED,PAID"
    assert headers["Authorization"].startswith("OAuth ")
    assert 'oauth_signature_method="HMAC-SHA1"' in headers["Authorization"]


async def test_inbound_orders_use_display_currency(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(re.compile(f"{BASE}/orders.*"), json=_load("orders_out.json"))
    (order,) = await _client(hass).async_get_inbound_orders(["SHIPPED"])
    assert order.currency == "USD"
    assert order.subtotal == Decimal("21.5000")
    assert aioclient_mock.mock_calls[0][1].query["direction"] == "out"


async def test_no_statuses_means_no_call(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    assert await _client(hass).async_get_store_orders([]) == []
    assert aioclient_mock.call_count == 0


async def test_inventory(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(
        re.compile(f"{BASE}/inventories.*"), json=_load("inventories.json")
    )
    lots = await _client(hass).async_get_inventory()
    assert [lot.lot_id for lot in lots] == ["1", "2"]
    assert lots[0].unit_cost == Decimal("0.0100")
    assert lots[0].condition == "new" and lots[0].listed
    # BrickLink's 0.0000 means no cost was entered.
    assert lots[1].unit_cost is None
    assert lots[1].condition == "used" and not lots[1].listed
    # A short page ends paging after one call.
    assert aioclient_mock.call_count == 1


async def test_inventory_stops_if_paging_is_ignored(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client_mod, "INVENTORY_PAGE_SIZE", 2)
    aioclient_mock.get(
        re.compile(f"{BASE}/inventories.*"), json=_load("inventories.json")
    )
    lots = await _client(hass).async_get_inventory()
    assert len(lots) == 2
    assert aioclient_mock.call_count == 2  # second page repeated the first


@pytest.mark.parametrize(
    ("status", "body", "error"),
    [
        (401, None, MarketplaceAuthError),
        (429, None, MarketplaceRateLimitError),
        (404, None, MarketplaceNotSupportedError),
        (500, None, MarketplaceConnectionError),
        (
            200,
            {"meta": {"code": 401, "message": "BAD_OAUTH_REQUEST"}},
            MarketplaceAuthError,
        ),
        (
            200,
            {"meta": {"code": 429, "message": "TOO_MANY"}},
            MarketplaceRateLimitError,
        ),
        (200, {"unexpected": True}, MarketplaceConnectionError),
    ],
)
async def test_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status, body, error
) -> None:
    aioclient_mock.get(re.compile(f"{BASE}/orders.*"), status=status, json=body)
    with pytest.raises(error):
        await _client(hass).async_get_store_orders(["PAID"])


async def test_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(re.compile(f"{BASE}/orders.*"), exc=TimeoutError())
    with pytest.raises(MarketplaceConnectionError):
        await _client(hass).async_validate()


def test_user_agent_version_matches_manifest() -> None:
    manifest = json.loads(
        (
            Path(__file__).parents[1] / "custom_components/bricklink/manifest.json"
        ).read_text()
    )
    assert manifest["version"] == client_mod.VERSION
    assert client_mod.USER_AGENT.startswith(f"ha-bricklink/{manifest['version']} ")
