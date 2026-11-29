"""Async BrickLink Store API v1 client. No Home Assistant imports.

Docs: https://www.bricklink.com/v3/api.page
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from decimal import Decimal, InvalidOperation
import logging
from typing import Any

import aiohttp

from .errors import (
    MarketplaceAuthError,
    MarketplaceConnectionError,
    MarketplaceError,
    MarketplaceNotSupportedError,
    MarketplaceRateLimitError,
)
from .models import Lot, Order
from .oauth import authorization_header

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://api.bricklink.com/api/store/v1"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=60)
# Identify the tool to BrickLink. Keep the version in step with
# manifest.json (a test checks this).
VERSION = "0.1.4"
USER_AGENT = f"ha-bricklink/{VERSION} (+https://github.com/bourboqui/ha-bricklink)"
INVENTORY_PAGE_SIZE = 500
MAX_INVENTORY_PAGES = 200

# BrickLink order statuses, in workflow order.
ORDER_STATUSES: tuple[str, ...] = (
    "PENDING",
    "UPDATED",
    "PROCESSING",
    "READY",
    "PAID",
    "PACKED",
    "SHIPPED",
    "RECEIVED",
    "COMPLETED",
    "OCR",
    "NPB",
    "NPX",
    "NRS",
    "NSS",
    "CANCELLED",
)


def _decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def _int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def parse_order(raw: Mapping[str, Any], *, use_display_cost: bool = False) -> Order:
    """Normalize one order from GET /orders or GET /orders/{id}.

    For orders placed as a buyer, ``disp_cost`` is in the buyer's currency,
    so inbound orders use it when present.
    """
    cost = raw.get("cost") or {}
    if use_display_cost and raw.get("disp_cost"):
        cost = raw["disp_cost"]
    return Order(
        order_id=str(raw["order_id"]),
        status=str(raw.get("status", "")).upper(),
        date_ordered=_datetime(raw.get("date_ordered")),
        date_status_changed=_datetime(raw.get("date_status_changed")),
        lots=_int(raw.get("unique_count")),
        pieces=_int(raw.get("total_count")),
        subtotal=_decimal(cost.get("subtotal")),
        grand_total=_decimal(cost.get("grand_total")),
        currency=cost.get("currency_code") or None,
    )


def parse_lot(raw: Mapping[str, Any]) -> Lot:
    """Normalize one lot from GET /inventories."""
    condition = {"N": "new", "U": "used"}.get(str(raw.get("new_or_used", "")))
    return Lot(
        lot_id=str(raw["inventory_id"]),
        quantity=_int(raw.get("quantity")) or 0,
        unit_price=_decimal(raw.get("unit_price")),
        unit_cost=_cost(raw.get("my_cost")),
        condition=condition,
        listed=not bool(raw.get("is_stock_room")),
    )


def _cost(value: Any) -> Decimal | None:
    """Return a lot's My Cost, treating 0 as not set.

    BrickLink reports 0.0000 for lots where no cost was entered, so a real
    zero cost cannot be told apart from a missing one. Treating 0 as missing
    matches Brick Owl, which returns null. Flagged for review in
    docs/BUILD_PLAN.md.
    """
    cost = _decimal(value)
    return cost if cost else None


class BrickLinkClient:
    """Minimal read-only BrickLink Store API client."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        consumer_key: str,
        consumer_secret: str,
        token_value: str,
        token_secret: str,
        base_url: str = BASE_URL,
    ) -> None:
        """Store the session and the four OAuth credentials."""
        self._session = session
        self._consumer_key = consumer_key
        self._consumer_secret = consumer_secret
        self._token_value = token_value
        self._token_secret = token_secret
        self._base_url = base_url.rstrip("/")

    async def _get(self, path: str, params: Mapping[str, str] | None = None) -> Any:
        """GET a path and return the unwrapped ``data`` payload."""
        url = f"{self._base_url}/{path.lstrip('/')}"
        query = dict(params or {})
        headers = {
            "Authorization": authorization_header(
                "GET",
                url,
                query,
                consumer_key=self._consumer_key,
                consumer_secret=self._consumer_secret,
                token=self._token_value,
                token_secret=self._token_secret,
            ),
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        try:
            async with self._session.get(
                url, params=query, headers=headers, timeout=REQUEST_TIMEOUT
            ) as resp:
                if resp.status == 429:
                    raise MarketplaceRateLimitError("HTTP 429 from BrickLink")
                if resp.status in (401, 403):
                    raise MarketplaceAuthError(f"HTTP {resp.status} from BrickLink")
                if resp.status == 404:
                    raise MarketplaceNotSupportedError(f"{path} returned 404")
                if resp.status >= 400:
                    raise MarketplaceConnectionError(
                        f"HTTP {resp.status} from BrickLink"
                    )
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MarketplaceConnectionError(str(err)) from err
        except ValueError as err:
            raise MarketplaceConnectionError("BrickLink returned invalid JSON") from err

        if not isinstance(body, dict) or "meta" not in body:
            raise MarketplaceConnectionError("Unexpected BrickLink response shape")
        # BrickLink reports API errors in meta, often with HTTP 200.
        meta = body.get("meta") or {}
        code = _int(meta.get("code")) or 200
        if code in (401, 403):
            raise MarketplaceAuthError(
                f"BrickLink {code}: {meta.get('message')} {meta.get('description')}"
            )
        if code == 429:
            raise MarketplaceRateLimitError(f"BrickLink {code}: {meta.get('message')}")
        if code == 404:
            raise MarketplaceNotSupportedError(f"BrickLink 404 for {path}")
        if code >= 400:
            raise MarketplaceError(f"BrickLink {code}: {meta.get('message')}")
        return body.get("data")

    async def _get_orders(
        self, direction: str, statuses: Iterable[str], *, inbound: bool
    ) -> list[Order]:
        wanted = sorted({s.upper() for s in statuses})
        if not wanted:
            return []
        data = await self._get(
            "orders",
            {"direction": direction, "status": ",".join(wanted), "filed": "false"},
        )
        orders = [parse_order(o, use_display_cost=inbound) for o in data or []]
        # Filter locally too, in case the API ignores the status parameter.
        return [o for o in orders if o.status in wanted]

    async def async_get_store_orders(self, statuses: Iterable[str]) -> list[Order]:
        """Return unfiled orders received as a seller, in the given statuses."""
        return await self._get_orders("in", statuses, inbound=False)

    async def async_get_inbound_orders(self, statuses: Iterable[str]) -> list[Order]:
        """Return unfiled orders placed as a buyer, in the given statuses."""
        return await self._get_orders("out", statuses, inbound=True)

    async def async_get_inventory(self) -> list[Lot]:
        """Return every lot in the store, paging if BrickLink paginates."""
        lots: list[Lot] = []
        seen: set[str] = set()
        for page in range(1, MAX_INVENTORY_PAGES + 1):
            data = await self._get(
                "inventories",
                {"page": str(page), "page_size": str(INVENTORY_PAGE_SIZE)},
            )
            batch = [parse_lot(raw) for raw in data or []]
            new = [lot for lot in batch if lot.lot_id not in seen]
            # Stop when a page brings nothing new: covers both "short last
            # page" and an API that ignores paging and repeats everything.
            if not new:
                break
            lots.extend(new)
            seen.update(lot.lot_id for lot in new)
            if len(batch) < INVENTORY_PAGE_SIZE:
                break
        else:
            _LOGGER.warning(
                "Stopped reading inventory after %s pages", MAX_INVENTORY_PAGES
            )
        return lots

    async def async_validate(self) -> None:
        """Make one cheap call that fails if the credentials are wrong."""
        await self._get("orders", {"direction": "in", "status": "PENDING"})
