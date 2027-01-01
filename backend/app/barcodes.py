from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import httpx

from .config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BarcodeLookupResult:
    barcode: str
    title: str
    source: str
    brand: Optional[str] = None
    category: Optional[str] = None


def is_barcode(value: str) -> bool:
    digits = "".join(ch for ch in value if ch.isdigit())
    return len(digits) in (8, 10, 12, 13, 14) and len(digits) == len(value.strip().replace("-", ""))


def is_isbn(digits: str) -> bool:
    return len(digits) == 10 or (len(digits) == 13 and digits.startswith(("978", "979")))


async def lookup_open_library(isbn: str) -> Optional[BarcodeLookupResult]:
    """Free, keyless lookup for books via Open Library API."""
    url = f"https://openlibrary.org/isbn/{isbn}.json"
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        resp = await client.get(url)
        if resp.status_code != 200:
            return None
        data = resp.json()

    title = (data.get("title") or "").strip()
    if not title:
        return None
    subtitle = (data.get("subtitle") or "").strip()
    full_title = f"{title}: {subtitle}" if subtitle else title

    # Try fetching first author name if available.
    author_name: Optional[str] = None
    authors = data.get("authors") or []
    if authors and isinstance(authors[0], dict) and authors[0].get("key"):
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                ar = await client.get(f"https://openlibrary.org{authors[0]['key']}.json")
                if ar.status_code == 200:
                    author_name = (ar.json().get("name") or "").strip() or None
        except Exception:
            pass

    display = f"{full_title} by {author_name}" if author_name else full_title
    return BarcodeLookupResult(
        barcode=isbn,
        title=display,
        source="Open Library",
        brand=author_name,
        category="Books",
    )


async def lookup_discogs(barcode: str) -> Optional[BarcodeLookupResult]:
    """Optional free Discogs lookup for vinyl, CDs, and cassettes (requires DISCOGS_TOKEN)."""
    if not settings.has_discogs:
        return None
    headers = {
        "Authorization": f"Discogs token={settings.discogs_token}",
        "User-Agent": "WorthItResaleApp/0.1",
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(
            "https://api.discogs.com/database/search",
            params={"barcode": barcode, "per_page": 1},
            headers=headers,
        )
        if resp.status_code != 200:
            return None
        results = resp.json().get("results") or []
    if not results:
        return None
    item = results[0]
    title = (item.get("title") or "").strip()
    if not title:
        return None
    year = item.get("year")
    fmt = ", ".join(item.get("format") or [])
    extra = " ".join(part for part in (str(year) if year else "", fmt) if part)
    full_title = f"{title} ({extra})" if extra else title
    return BarcodeLookupResult(
        barcode=barcode,
        title=full_title,
        source="Discogs",
        category="Music / Vinyl / CD",
    )


async def lookup_upcitemdb(barcode: str) -> Optional[BarcodeLookupResult]:
    """Free trial tier UPC/EAN lookup (100/day, no key required)."""
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(
            "https://api.upcitemdb.com/prod/trial/lookup",
            params={"upc": barcode},
        )
        if resp.status_code != 200:
            return None
        items = resp.json().get("items") or []
    if not items:
        return None
    item = items[0]
    title = (item.get("title") or "").strip()
    if not title:
        return None
    return BarcodeLookupResult(
        barcode=barcode,
        title=title,
        source="UPCitemdb",
        brand=(item.get("brand") or "").strip() or None,
        category=(item.get("category") or "").strip() or None,
    )


async def resolve_barcode(raw_barcode: str) -> Optional[BarcodeLookupResult]:
    """Try Open Library (books), Discogs (music), and UPCitemdb (general retail)."""
    digits = "".join(ch for ch in raw_barcode if ch.isdigit())
    if len(digits) < 8:
        return None

    lookups = []
    if is_isbn(digits):
        lookups.append(lookup_open_library)
    lookups.append(lookup_discogs)
    lookups.append(lookup_upcitemdb)

    for fn in lookups:
        try:
            result = await fn(digits)
            if result is not None:
                logger.info("Resolved barcode %s via %s: %s", digits, result.source, result.title)
                return result
        except Exception as exc:
            logger.warning("Barcode lookup %s failed for %s: %s", fn.__name__, digits, exc)
    return None
