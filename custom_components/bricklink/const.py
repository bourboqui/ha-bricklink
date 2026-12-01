"""Constants for the BrickLink integration.

Marketplace-specific values live here and in marketplace.py; every other
module under custom_components/ is identical to its ha-brickowl twin.
"""

from __future__ import annotations

from typing import Final

from .api import ORDER_STATUSES as API_ORDER_STATUSES

DOMAIN: Final = "bricklink"
MARKETPLACE_NAME: Final = "BrickLink"
ATTRIBUTION: Final = "Data provided by BrickLink (https://www.bricklink.com)"

# Credentials stored in the config entry, in form order. All are masked in
# the forms and redacted from diagnostics.
CREDENTIAL_FIELDS: Final[tuple[str, ...]] = (
    "consumer_key",
    "consumer_secret",
    "token_value",
    "token_secret",
)
# Non-secret fields asked for before the credentials, shown as plain text and
# pre-filled on reauth. Entries missing one are sent to reauth.
IDENTITY_FIELDS: Final[tuple[str, ...]] = ()
# Where users get their credentials; linked from the setup form.
CREDENTIALS_URL: Final = "https://www.bricklink.com/v2/api/register_consumer.page"
# BrickLink ties access tokens to an IP address, so the setup form shows the
# public IP Home Assistant reaches the internet from.
SHOW_PUBLIC_IP: Final = True

# Which credential identifies the account. Hashed into the config entry's
# unique ID, which only detects duplicate setups; entities use the entry ID.
ACCOUNT_ID_FIELD: Final = "token_value"

# Options (identical keys in both integrations).
CONF_ORDERS_INTERVAL: Final = "orders_interval"
CONF_INVENTORY_INTERVAL: Final = "inventory_interval"
CONF_FETCH_INBOUND: Final = "fetch_inbound"
CONF_OPEN_STATUSES: Final = "open_statuses"
CONF_TO_PICK_STATUSES: Final = "to_pick_statuses"
CONF_TO_SHIP_STATUSES: Final = "to_ship_statuses"
CONF_INBOUND_STATUSES: Final = "inbound_statuses"

# Poll intervals in minutes.
DEFAULT_ORDERS_INTERVAL: Final = 10
MIN_ORDERS_INTERVAL: Final = 5
DEFAULT_INVENTORY_INTERVAL: Final = 60
MIN_INVENTORY_INTERVAL: Final = 30
MAX_INTERVAL: Final = 1440

ORDER_STATUSES: Final[tuple[str, ...]] = API_ORDER_STATUSES

# Default status mapping. PAID and PACKED are unconfirmed against live data.
DEFAULT_OPEN_STATUSES: Final[tuple[str, ...]] = (
    "PENDING",
    "UPDATED",
    "PROCESSING",
    "READY",
    "PAID",
    "PACKED",
)
DEFAULT_TO_PICK_STATUSES: Final[tuple[str, ...]] = ("PAID",)
DEFAULT_TO_SHIP_STATUSES: Final[tuple[str, ...]] = ("PROCESSING", "PACKED")
# Orders I placed as a buyer that have not arrived yet.
DEFAULT_INBOUND_STATUSES: Final[tuple[str, ...]] = (
    "PENDING",
    "UPDATED",
    "PROCESSING",
    "READY",
    "PAID",
    "PACKED",
    "SHIPPED",
)
