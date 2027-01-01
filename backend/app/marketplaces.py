from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from pydantic import BaseModel

from .config import settings
from .models import ComparableListing, ItemCondition, Marketplace

logger = logging.getLogger(__name__)


class _GeminiCompItem(BaseModel):
    marketplace: str
    title: str
    price_usd: float
    shipping_usd: float = 0.0
    is_sold: bool = True
    note: str = "approx resale comp"


class _GeminiCompList(BaseModel):
    comps: list[_GeminiCompItem]


async def _fetch_ebay_token() -> Optional[str]:
    if not settings.has_ebay:
        return None
    token_url = (
        "https://api.ebay.com/identity/v1/oauth2/token"
        if settings.ebay_env == "PRODUCTION"
        else "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
    )
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            token_url,
            auth=(settings.ebay_client_id, settings.ebay_client_secret),
            data={
                "grant_type": "client_credentials",
                "scope": "https://api.ebay.com/oauth/api_scope",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        resp.raise_for_status()
        return resp.json().get("access_token")


async def fetch_ebay_active_comps(
    query: str,
    limit: int = 10,
) -> list[ComparableListing]:
    token = await _fetch_ebay_token()
    if not token:
        return []
    base_url = (
        "https://api.ebay.com/buy/browse/v1/item_summary/search"
        if settings.ebay_env == "PRODUCTION"
        else "https://api.sandbox.ebay.com/buy/browse/v1/item_summary/search"
    )
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            base_url,
            params={"q": query, "limit": limit},
            headers={"Authorization": f"Bearer {token}"},
        )
        resp.raise_for_status()
        items = resp.json().get("itemSummaries") or []

    comps: list[ComparableListing] = []
    for item in items:
        price_str = (item.get("price") or {}).get("value")
        if price_str is None:
            continue
        price_cents = int(round(float(price_str) * 100))
        shipping_cents = 0
        options = item.get("shippingOptions") or []
        if options:
            ship_val = ((options[0].get("shippingCost") or {}).get("value")) or "0"
            shipping_cents = int(round(float(ship_val) * 100))
        comps.append(
            ComparableListing(
                id=str(item.get("itemId", "")),
                marketplace=Marketplace.EBAY,
                title=item.get("title", query),
                condition=_map_ebay_condition(item.get("condition")),
                price_cents=price_cents,
                shipping_cents=shipping_cents,
                total_price_cents=price_cents + shipping_cents,
                is_sold=False,
                sold_or_listed_at=item.get("itemCreationDate"),
                image_url=(item.get("image") or {}).get("imageUrl"),
                listing_url=item.get("itemWebUrl"),
            )
        )
    return comps


def _extract_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def build_marketplace_search_url(marketplace: Marketplace, query: str, is_sold: bool = False) -> str:
    q = quote_plus(query.strip())
    if marketplace == Marketplace.EBAY:
        sold_flags = "&LH_Complete=1&LH_Sold=1" if is_sold else ""
        return f"https://www.ebay.com/sch/i.html?_nkw={q}{sold_flags}"
    if marketplace == Marketplace.MERCARI:
        sold_flags = "&itemStatuses=3" if is_sold else ""
        return f"https://www.mercari.com/search/?keyword={q}{sold_flags}"
    if marketplace == Marketplace.POSHMARK:
        sold_flags = "&availability=sold_out" if is_sold else ""
        return f"https://poshmark.com/search?query={q}{sold_flags}"
    if marketplace == Marketplace.FACEBOOK_MARKETPLACE:
        return f"https://www.facebook.com/marketplace/search/?query={q}"
    if marketplace == Marketplace.DEPOP:
        return f"https://www.depop.com/search/?q={q}"
    return f"https://www.ebay.com/sch/i.html?_nkw={q}"


def _parse_gemini_comps(
    data: dict,
    fallback_query: str,
    condition: ItemCondition,
    selected: list[Marketplace],
) -> list[ComparableListing]:
    allowed = {m.value for m in selected}
    items = data.get("comps") or []
    comps: list[ComparableListing] = []
    for idx, entry in enumerate(items):
        try:
            price_usd = float(entry.get("price_usd", 0))
            shipping_usd = float(entry.get("shipping_usd", 0) or 0)
        except (TypeError, ValueError):
            continue
        if price_usd <= 0:
            continue
        raw_mkt = str(entry.get("marketplace", "EBAY")).upper().replace(" ", "_")
        if raw_mkt == "FB_MARKETPLACE" or raw_mkt == "FACEBOOK":
            raw_mkt = Marketplace.FACEBOOK_MARKETPLACE.value
        mkt = Marketplace(raw_mkt) if raw_mkt in allowed else selected[idx % len(selected)]
        price_cents = int(round(price_usd * 100))
        ship_cents = int(round(max(0.0, shipping_usd) * 100))
        comps.append(
            ComparableListing(
                id=f"gemini-{mkt.value.lower()}-{idx}",
                marketplace=mkt,
                title=str(entry.get("title") or fallback_query)[:120],
                condition=condition,
                price_cents=price_cents,
                shipping_cents=ship_cents,
                total_price_cents=price_cents + ship_cents,
                is_sold=bool(entry.get("is_sold", False)),
                sold_or_listed_at=entry.get("note") or None,
                image_url=None,
                listing_url=entry.get("url") or build_marketplace_search_url(
                    mkt, fallback_query, is_sold=bool(entry.get("is_sold", False))
                ),
            )
        )
    return comps


async def fetch_gemini_market_comps(
    query: str,
    condition: ItemCondition,
    marketplaces: list[Marketplace],
) -> list[ComparableListing]:
    """Use Gemini (+ Google Search grounding when available) for realistic resale comps."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    mkt_names = ", ".join(m.value for m in marketplaces)
    prompt = f"""
Find realistic current USED / secondhand resale prices in USD for:
Item: "{query}"
Condition: {condition.value}

Be honest and accurate — if it's a $5 mug or $12 book, give $5–$12 prices, NOT inflated retail or luxury numbers.
Return 4 to 8 comparable listings across these marketplaces: {mkt_names}.

Respond ONLY with valid JSON (no prose, no markdown fences):
{{
  "comps": [
    {{
      "marketplace": "EBAY",
      "title": "Short comparable listing title",
      "price_usd": 12.50,
      "shipping_usd": 5.00,
      "is_sold": true,
      "note": "approx resale comp",
      "url": null
    }}
  ]
}}
""".strip()

    candidate_models = [settings.gemini_model]
    for fallback in ("gemini-3.5-flash", "gemini-2.5-flash-lite"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    # 1. Try Google Search grounding only when explicitly enabled (requires paid Gemini quota).
    if settings.enable_search_grounding:
        for model_name in candidate_models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        tools=[types.Tool(google_search=types.GoogleSearch())],
                        temperature=0.1,
                    ),
                )
                data = _extract_json_object(response.text or "")
                comps = _parse_gemini_comps(data, query, condition, marketplaces)
                if comps:
                    return comps
            except Exception as exc:
                logger.warning("Gemini search-grounded lookup unavailable on %s: %s", model_name, exc)
                if "503" in str(exc) or "UNAVAILABLE" in str(exc) or "429" in str(exc):
                    await asyncio.sleep(0.8)

    # 2. Direct Gemini resale estimate with strict JSON schema (no unescaped-quote failures).
    last_exc: Exception | None = None
    for model_name in candidate_models:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=_GeminiCompList,
                        temperature=0.1,
                    ),
                )
                parsed = getattr(response, "parsed", None)
                if parsed is not None and hasattr(parsed, "model_dump"):
                    data = parsed.model_dump()
                else:
                    data = _extract_json_object(response.text or "")
                comps = _parse_gemini_comps(data, query, condition, marketplaces)
                if comps:
                    return comps
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini direct price estimate failed on %s (attempt %d): %s", model_name, attempt + 1, exc)
                if "503" in str(exc) or "UNAVAILABLE" in str(exc) or "429" in str(exc):
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue
                break
    if last_exc:
        raise last_exc
    return []


def _map_ebay_condition(raw: Optional[str]) -> ItemCondition:
    if not raw:
        return ItemCondition.GOOD
    text = raw.lower()
    if "new" in text and "open" not in text and "like" not in text:
        return ItemCondition.NEW
    if "like new" in text or "open box" in text or "excellent" in text:
        return ItemCondition.LIKE_NEW
    if "parts" in text or "not working" in text:
        return ItemCondition.PARTS
    if "acceptable" in text or "fair" in text:
        return ItemCondition.FAIR
    return ItemCondition.GOOD


def _mock_comps(
    query: str,
    condition: ItemCondition,
    marketplaces: list[Marketplace],
) -> list[ComparableListing]:
    """Deterministic sample comps used only when no API keys are configured."""
    digest = hashlib.sha256(query.lower().encode("utf-8")).digest()
    base_cents = 1500 + (digest[0] % 10) * 500  # $15 - $60 neutral demo anchor
    offsets = [-0.16, -0.07, 0.0, 0.08, 0.14, 0.22]
    results: list[ComparableListing] = []
    for idx, market in enumerate(marketplaces):
        for j in range(2):
            off = offsets[(idx + j) % len(offsets)]
            price_cents = max(500, int(round(base_cents * (1.0 + off))))
            ship_cents = 0 if market == Marketplace.FACEBOOK_MARKETPLACE else 650
            results.append(
                ComparableListing(
                    id=f"mock-{market.value.lower()}-{idx}-{j}",
                    marketplace=market,
                    title=f"{query} ({'Sold' if j == 0 else 'Listed'} #{idx + 1})",
                    condition=condition,
                    price_cents=price_cents,
                    shipping_cents=ship_cents,
                    total_price_cents=price_cents + ship_cents,
                    is_sold=(j == 0),
                    sold_or_listed_at="2026-12-20" if j == 0 else "2026-12-29",
                    image_url=None,
                    listing_url=build_marketplace_search_url(market, query, is_sold=(j == 0)),
                )
            )
    return results


async def fetch_comparable_listings(
    query: str,
    condition: ItemCondition = ItemCondition.GOOD,
    marketplaces: Optional[list[Marketplace]] = None,
) -> tuple[list[ComparableListing], bool]:
    """
    Fetch comps across requested marketplaces.

    Priority:
    1. Live eBay Browse API when EBAY_CLIENT_ID / EBAY_CLIENT_SECRET are set.
    2. Gemini (+ Google Search grounding when available) when GEMINI_API_KEY is set.
    3. Deterministic mock comps only if no keys are configured and ALLOW_MOCK_FALLBACK=true.
    """
    selected = marketplaces or list(Marketplace)
    comps: list[ComparableListing] = []

    if Marketplace.EBAY in selected and settings.has_ebay:
        try:
            comps.extend(await fetch_ebay_active_comps(query=query))
        except Exception as exc:
            logger.warning("eBay lookup failed: %s", exc)

    if comps:
        return comps, False

    if settings.has_gemini:
        try:
            gemini_comps = await fetch_gemini_market_comps(
                query=query,
                condition=condition,
                marketplaces=selected,
            )
            if gemini_comps:
                return gemini_comps, False
        except Exception as exc:
            logger.warning("Gemini price lookup failed: %s", exc)

    if settings.allow_mock_fallback:
        return _mock_comps(query=query, condition=condition, marketplaces=selected), True
    return [], False
