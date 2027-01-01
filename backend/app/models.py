from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ItemCondition(str, Enum):
    NEW = "NEW"
    LIKE_NEW = "LIKE_NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    PARTS = "PARTS"


class Marketplace(str, Enum):
    EBAY = "EBAY"
    MERCARI = "MERCARI"
    POSHMARK = "POSHMARK"
    FACEBOOK_MARKETPLACE = "FACEBOOK_MARKETPLACE"
    DEPOP = "DEPOP"


class CompSourceType(str, Enum):
    SOLD = "SOLD"
    ACTIVE = "ACTIVE"
    MIXED = "MIXED"


class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class MarketplaceFeeRule(BaseModel):
    marketplace: Marketplace
    display_name: str
    fee_percent: float = Field(ge=0.0, le=1.0)
    fixed_fee_cents: int = Field(ge=0)
    default_shipping_cents: int = Field(ge=0)
    notes: str


# Baseline seller fee rules (configurable by the client in Settings).
MARKETPLACE_FEE_RULES: dict[Marketplace, MarketplaceFeeRule] = {
    Marketplace.EBAY: MarketplaceFeeRule(
        marketplace=Marketplace.EBAY,
        display_name="eBay",
        fee_percent=0.136,
        fixed_fee_cents=40,
        default_shipping_cents=950,
        notes="Typical final value fee for most categories; excludes promoted listings.",
    ),
    Marketplace.MERCARI: MarketplaceFeeRule(
        marketplace=Marketplace.MERCARI,
        display_name="Mercari",
        fee_percent=0.10,
        fixed_fee_cents=0,
        default_shipping_cents=899,
        notes="Standard selling fee; verify current buyer/seller fee split in app.",
    ),
    Marketplace.POSHMARK: MarketplaceFeeRule(
        marketplace=Marketplace.POSHMARK,
        display_name="Poshmark",
        fee_percent=0.20,
        fixed_fee_cents=0,
        default_shipping_cents=797,
        notes="Flat $2.95 under $15, 20% at $15 or above (approximated here at 20%).",
    ),
    Marketplace.FACEBOOK_MARKETPLACE: MarketplaceFeeRule(
        marketplace=Marketplace.FACEBOOK_MARKETPLACE,
        display_name="Facebook Marketplace",
        fee_percent=0.0,
        fixed_fee_cents=0,
        default_shipping_cents=0,
        notes="0% fee for local pickup; shipped orders typically incur a selling fee.",
    ),
    Marketplace.DEPOP: MarketplaceFeeRule(
        marketplace=Marketplace.DEPOP,
        display_name="Depop",
        fee_percent=0.033,
        fixed_fee_cents=45,
        default_shipping_cents=799,
        notes="Payment processing approximation for US sellers (0% marketplace fee).",
    ),
}


class IdentificationResult(BaseModel):
    title: str
    brand: Optional[str] = None
    model: Optional[str] = None
    category: Optional[str] = None
    search_query: str
    suggested_condition: ItemCondition = ItemCondition.GOOD
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    clarifying_chips: list[str] = Field(default_factory=list)
    used_mock: bool = False


class ComparableListing(BaseModel):
    id: str
    marketplace: Marketplace
    title: str
    condition: ItemCondition
    price_cents: int = Field(ge=0)
    shipping_cents: int = Field(ge=0)
    total_price_cents: int = Field(ge=0)
    is_sold: bool
    sold_or_listed_at: Optional[str] = None
    image_url: Optional[str] = None
    listing_url: Optional[str] = None


class NetPayoutBreakdown(BaseModel):
    marketplace: Marketplace
    gross_sale_cents: int
    platform_fee_cents: int
    estimated_shipping_cents: int
    net_payout_cents: int


class ValuationResponse(BaseModel):
    identification: IdentificationResult
    condition: ItemCondition
    price_low_cents: int
    price_median_cents: int
    price_high_cents: int
    currency: str = "USD"
    data_source_type: CompSourceType
    confidence: ConfidenceLevel
    comparables: list[ComparableListing]
    net_payouts: list[NetPayoutBreakdown]
    used_mock_comps: bool = False
