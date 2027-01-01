from __future__ import annotations

import logging
import time
from collections import defaultdict
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .barcodes import is_barcode, resolve_barcode
from .config import settings
from .marketplaces import fetch_comparable_listings
from .models import (
    MARKETPLACE_FEE_RULES,
    IdentificationResult,
    ItemCondition,
    Marketplace,
    MarketplaceFeeRule,
    ValuationResponse,
)
from .pricing import summarize_valuation
from .vision import identify_item_with_gemini, read_barcode_with_gemini

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().parent / "static"

# Simple in-memory per-IP daily quota to protect Gemini API credits.
_scan_buckets: dict[str, list[float]] = defaultdict(list)


def _enforce_guard(request: Request, count_scan: bool = False) -> None:
    if settings.worthit_passcode:
        provided = (
            request.headers.get("X-WorthIt-Passcode")
            or request.query_params.get("passcode")
            or ""
        ).strip()
        if provided != settings.worthit_passcode:
            raise HTTPException(status_code=401, detail="Invalid or missing WorthIt passcode.")

    if count_scan and settings.daily_scan_limit > 0:
        client_ip = (
            request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            or (request.client.host if request.client else "unknown")
        )
        now = time.time()
        cutoff = now - 86400.0
        recent = [ts for ts in _scan_buckets[client_ip] if ts > cutoff]
        if len(recent) >= settings.daily_scan_limit:
            raise HTTPException(
                status_code=429,
                detail=f"Daily scan limit reached ({settings.daily_scan_limit}/day). Try again tomorrow!",
            )
        recent.append(now)
        _scan_buckets[client_ip] = recent

app = FastAPI(
    title="WorthIt Valuation API",
    version="0.1.0",
    description="Photo-to-value backend powered by Gemini Vision and multi-marketplace comps.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def serve_pwa() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.json", include_in_schema=False)
async def serve_manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")


def _parse_marketplaces(raw: Optional[str]) -> list[Marketplace]:
    if not raw:
        return list(Marketplace)
    parsed: list[Marketplace] = []
    for token in raw.split(","):
        key = token.strip().upper()
        if key in Marketplace._value2member_map_:
            parsed.append(Marketplace(key))
    return parsed or list(Marketplace)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/marketplaces", response_model=list[MarketplaceFeeRule])
async def list_marketplaces() -> list[MarketplaceFeeRule]:
    return list(MARKETPLACE_FEE_RULES.values())


@app.post("/v1/barcode")
async def scan_barcode(request: Request, image: UploadFile = File(...)) -> dict[str, Optional[str]]:
    _enforce_guard(request, count_scan=True)
    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    mime_type = image.content_type or "image/jpeg"
    code = await read_barcode_with_gemini(image_bytes=image_bytes, mime_type=mime_type)
    return {"barcode": code}


@app.post("/v1/estimate", response_model=ValuationResponse)
async def estimate_item(
    request: Request,
    image: UploadFile = File(...),
    barcode: Optional[str] = Form(default=None),
    condition: Optional[ItemCondition] = Form(default=None),
    hint: Optional[str] = Form(default=None),
    marketplaces: Optional[str] = Form(default=None),
) -> ValuationResponse:
    _enforce_guard(request, count_scan=True)
    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    mime_type = image.content_type or "image/jpeg"

    # Enrich hint with free barcode databases (Open Library, Discogs, UPCitemdb)
    enriched_hint = hint
    barcode_match = await resolve_barcode(barcode) if barcode else None
    if barcode_match:
        label = f"{barcode_match.title} (matched via {barcode_match.source})"
        enriched_hint = f"{hint} — {label}" if hint else label

    try:
        ident = await identify_item_with_gemini(
            image_bytes=image_bytes,
            mime_type=mime_type,
            barcode=barcode,
            hint=enriched_hint,
        )
    except Exception as exc:
        logger.exception("Gemini identification failed")
        raise HTTPException(status_code=502, detail=f"Gemini error: {exc}") from exc

    if barcode_match and not ident.brand:
        ident.brand = barcode_match.brand
    if barcode_match and not ident.category:
        ident.category = barcode_match.category
    target_condition = condition or ident.suggested_condition
    selected_markets = _parse_marketplaces(marketplaces)

    comps, used_mock_comps = await fetch_comparable_listings(
        query=ident.search_query,
        condition=target_condition,
        marketplaces=selected_markets,
    )
    low, median, high, source_type, confidence, net_payouts = summarize_valuation(
        comps=comps,
        target_condition=target_condition,
        identification_confidence=ident.confidence,
        marketplaces=selected_markets,
    )
    return ValuationResponse(
        identification=ident,
        condition=target_condition,
        price_low_cents=low,
        price_median_cents=median,
        price_high_cents=high,
        data_source_type=source_type,
        confidence=confidence,
        comparables=comps,
        net_payouts=net_payouts,
        used_mock_comps=used_mock_comps,
    )


@app.get("/v1/comps", response_model=ValuationResponse)
async def requery_comps(
    request: Request,
    query: str = Query(..., min_length=2),
    condition: ItemCondition = Query(default=ItemCondition.GOOD),
    marketplaces: Optional[str] = Query(default=None),
) -> ValuationResponse:
    _enforce_guard(request, count_scan=False)
    selected_markets = _parse_marketplaces(marketplaces)
    display_title = query
    search_query = query
    resolved_brand = None
    resolved_category = None

    if is_barcode(query):
        match = await resolve_barcode(query)
        if match:
            display_title = match.title
            search_query = match.title
            resolved_brand = match.brand
            resolved_category = match.category

    comps, used_mock_comps = await fetch_comparable_listings(
        query=search_query,
        condition=condition,
        marketplaces=selected_markets,
    )
    low, median, high, source_type, confidence, net_payouts = summarize_valuation(
        comps=comps,
        target_condition=condition,
        identification_confidence=0.85,
        marketplaces=selected_markets,
    )
    ident = IdentificationResult(
        title=display_title,
        brand=resolved_brand,
        category=resolved_category,
        search_query=search_query,
        suggested_condition=condition,
        confidence=0.85,
        used_mock=False,
    )
    return ValuationResponse(
        identification=ident,
        condition=condition,
        price_low_cents=low,
        price_median_cents=median,
        price_high_cents=high,
        data_source_type=source_type,
        confidence=confidence,
        comparables=comps,
        net_payouts=net_payouts,
        used_mock_comps=used_mock_comps,
    )
