from __future__ import annotations

import statistics
from typing import Iterable

from .models import (
    MARKETPLACE_FEE_RULES,
    ComparableListing,
    CompSourceType,
    ConfidenceLevel,
    ItemCondition,
    Marketplace,
    NetPayoutBreakdown,
)

# Relative multipliers compared to GOOD baseline when comps span mixed conditions.
CONDITION_MULTIPLIERS: dict[ItemCondition, float] = {
    ItemCondition.NEW: 1.30,
    ItemCondition.LIKE_NEW: 1.15,
    ItemCondition.GOOD: 1.00,
    ItemCondition.FAIR: 0.78,
    ItemCondition.PARTS: 0.40,
}


def filter_outliers_iqr(values: list[int]) -> list[int]:
    """Trim extreme low/high prices using the 1.5 * IQR rule when sample size allows."""
    if len(values) < 4:
        return list(values)
    sorted_vals = sorted(values)
    quartiles = statistics.quantiles(sorted_vals, n=4, method="inclusive")
    q1, q3 = quartiles[0], quartiles[2]
    iqr = q3 - q1
    if iqr <= 0:
        return sorted_vals
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    filtered = [v for v in sorted_vals if low <= v <= high]
    return filtered if filtered else sorted_vals


def adjust_price_for_condition(
    price_cents: int,
    source_condition: ItemCondition,
    target_condition: ItemCondition,
) -> int:
    if source_condition == target_condition:
        return price_cents
    ratio = CONDITION_MULTIPLIERS[target_condition] / CONDITION_MULTIPLIERS[source_condition]
    return max(100, int(round(price_cents * ratio)))


def compute_source_type(comps: Iterable[ComparableListing]) -> CompSourceType:
    comp_list = list(comps)
    if not comp_list:
        return CompSourceType.ACTIVE
    sold_count = sum(1 for c in comp_list if c.is_sold)
    if sold_count == len(comp_list):
        return CompSourceType.SOLD
    if sold_count == 0:
        return CompSourceType.ACTIVE
    return CompSourceType.MIXED


def compute_confidence(
    comps: list[ComparableListing],
    identification_confidence: float,
    price_low_cents: int,
    price_median_cents: int,
    price_high_cents: int,
) -> ConfidenceLevel:
    if not comps:
        return ConfidenceLevel.LOW
    sold_count = sum(1 for c in comps if c.is_sold)
    spread_ratio = (
        (price_high_cents - price_low_cents) / price_median_cents
        if price_median_cents > 0
        else 1.0
    )
    if sold_count >= 6 and identification_confidence >= 0.7 and spread_ratio <= 0.75:
        return ConfidenceLevel.HIGH
    if len(comps) >= 3 and identification_confidence >= 0.45:
        return ConfidenceLevel.MEDIUM
    return ConfidenceLevel.LOW


def calculate_net_payout(
    gross_sale_cents: int,
    marketplace: Marketplace,
    shipping_override_cents: int | None = None,
) -> NetPayoutBreakdown:
    rule = MARKETPLACE_FEE_RULES[marketplace]
    # Poshmark uses a flat $2.95 fee under $15.00
    if marketplace == Marketplace.POSHMARK and gross_sale_cents < 1500:
        platform_fee = 295
    else:
        platform_fee = int(round(gross_sale_cents * rule.fee_percent)) + rule.fixed_fee_cents
    shipping = (
        rule.default_shipping_cents
        if shipping_override_cents is None
        else max(0, shipping_override_cents)
    )
    net = max(0, gross_sale_cents - platform_fee - shipping)
    return NetPayoutBreakdown(
        marketplace=marketplace,
        gross_sale_cents=gross_sale_cents,
        platform_fee_cents=platform_fee,
        estimated_shipping_cents=shipping,
        net_payout_cents=net,
    )


def summarize_valuation(
    comps: list[ComparableListing],
    target_condition: ItemCondition,
    identification_confidence: float,
    marketplaces: list[Marketplace] | None = None,
) -> tuple[int, int, int, CompSourceType, ConfidenceLevel, list[NetPayoutBreakdown]]:
    if not comps:
        empty_payouts = [
            calculate_net_payout(0, m)
            for m in (marketplaces or list(MARKETPLACE_FEE_RULES.keys()))
        ]
        return 0, 0, 0, CompSourceType.ACTIVE, ConfidenceLevel.LOW, empty_payouts

    adjusted = [
        adjust_price_for_condition(c.total_price_cents, c.condition, target_condition)
        for c in comps
    ]
    cleaned = filter_outliers_iqr(adjusted)
    cleaned.sort()

    low_cents = cleaned[0]
    median_cents = int(round(statistics.median(cleaned)))
    high_cents = cleaned[-1]
    source_type = compute_source_type(comps)
    confidence = compute_confidence(
        comps, identification_confidence, low_cents, median_cents, high_cents
    )
    payout_markets = marketplaces or list(MARKETPLACE_FEE_RULES.keys())
    net_payouts = [calculate_net_payout(median_cents, m) for m in payout_markets]
    return low_cents, median_cents, high_cents, source_type, confidence, net_payouts
