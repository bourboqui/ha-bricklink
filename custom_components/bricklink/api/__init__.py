"""HA-free BrickLink API client. Do not import homeassistant in this package."""

from .client import ORDER_STATUSES, BrickLinkClient
from .errors import (
    MarketplaceAuthError,
    MarketplaceConnectionError,
    MarketplaceError,
    MarketplaceNotSupportedError,
    MarketplaceRateLimitError,
)
from .models import Lot, Order
from .summary import (
    InventorySummary,
    OrderGroup,
    OrdersSummary,
    summarize_inventory,
    summarize_orders,
)

Client = BrickLinkClient

__all__ = [
    "ORDER_STATUSES",
    "BrickLinkClient",
    "Client",
    "InventorySummary",
    "Lot",
    "MarketplaceAuthError",
    "MarketplaceConnectionError",
    "MarketplaceError",
    "MarketplaceNotSupportedError",
    "MarketplaceRateLimitError",
    "Order",
    "OrderGroup",
    "OrdersSummary",
    "summarize_inventory",
    "summarize_orders",
]
