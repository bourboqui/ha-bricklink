"""Glue between Home Assistant and the BrickLink API client.

This is one of the few modules that differs from ha-brickowl.
"""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
from typing import Any

import aiohttp

from .api import BrickLinkClient
from .const import ACCOUNT_ID_FIELD


def create_client(
    session: aiohttp.ClientSession, data: Mapping[str, Any]
) -> BrickLinkClient:
    """Build an API client from config entry data."""
    return BrickLinkClient(
        session,
        consumer_key=data["consumer_key"],
        consumer_secret=data["consumer_secret"],
        token_value=data["token_value"],
        token_secret=data["token_secret"],
    )


def account_unique_id(data: Mapping[str, Any]) -> str:
    """Return a stable, non-reversible ID for the account."""
    return hashlib.sha256(str(data[ACCOUNT_ID_FIELD]).encode()).hexdigest()[:16]
