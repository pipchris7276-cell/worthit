from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.barcodes import is_barcode, is_isbn
from app.marketplaces import _mock_comps, fetch_comparable_listings
from app.models import ComparableListing, ItemCondition, Marketplace
from app.pricing import (
    adjust_price_for_condition,
    calculate_net_payout,
    filter_outliers_iqr,
    summarize_valuation,
)


def test_filter_outliers_iqr_trims_extremes() -> None:
    prices = [500, 9500, 9800, 10000, 10200, 10500, 99900]
    cleaned = filter_outliers_iqr(prices)
    assert 500 not in cleaned
    assert 99900 not in cleaned
    assert 10000 in cleaned


def test_condition_adjustment_scales_up_and_down() -> None:
    assert adjust_price_for_condition(10000, ItemCondition.GOOD, ItemCondition.NEW) == 13000
    assert adjust_price_for_condition(10000, ItemCondition.GOOD, ItemCondition.PARTS) == 4000
    assert adjust_price_for_condition(10000, ItemCondition.GOOD, ItemCondition.GOOD) == 10000


def test_calculate_net_payout_marketplace_rules() -> None:
    fb = calculate_net_payout(10000, Marketplace.FACEBOOK_MARKETPLACE)
    assert fb.platform_fee_cents == 0
    assert fb.estimated_shipping_cents == 0
    assert fb.net_payout_cents == 10000

    posh_low = calculate_net_payout(1000, Marketplace.POSHMARK)
    assert posh_low.platform_fee_cents == 295

    ebay = calculate_net_payout(10000, Marketplace.EBAY)
    assert ebay.platform_fee_cents == 1400  # 13.6% + $0.40
    assert ebay.net_payout_cents == 10000 - 1400 - 950


def test_summarize_valuation_end_to_end() -> None:
    comps = [
        ComparableListing(
            id=f"c{i}",
            marketplace=Marketplace.EBAY,
            title=f"Item {i}",
            condition=ItemCondition.GOOD,
            price_cents=p,
            shipping_cents=500,
            total_price_cents=p + 500,
            is_sold=True,
        )
        for i, p in enumerate([9000, 9500, 10000, 10500, 11000, 11200])
    ]
    low, median, high, source_type, confidence, payouts = summarize_valuation(
        comps=comps,
        target_condition=ItemCondition.GOOD,
        identification_confidence=0.9,
        marketplaces=[Marketplace.EBAY, Marketplace.MERCARI],
    )
    assert low <= median <= high
    assert source_type.value == "SOLD"
    assert confidence.value == "HIGH"
    assert len(payouts) == 2


def test_mock_comps_cover_all_selected_marketplaces() -> None:
    markets = [
        Marketplace.EBAY,
        Marketplace.MERCARI,
        Marketplace.POSHMARK,
        Marketplace.FACEBOOK_MARKETPLACE,
        Marketplace.DEPOP,
    ]
    comps = _mock_comps("Sony WH-1000XM4", ItemCondition.GOOD, markets)
    assert {c.marketplace for c in comps} == set(markets)


def test_barcode_and_isbn_helpers() -> None:
    assert is_barcode("027242919419") is True
    assert is_barcode("978-0-14-312774-1") is True
    assert is_barcode("Sony WH-1000XM4") is False
    assert is_isbn("9780143127741") is True
    assert is_isbn("0143127748") is True
    assert is_isbn("027242919419") is False
