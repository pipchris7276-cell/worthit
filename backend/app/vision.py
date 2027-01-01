from __future__ import annotations

import asyncio
import json
import logging
from typing import Optional

from .config import settings
from .models import IdentificationResult, ItemCondition

logger = logging.getLogger(__name__)

_IDENTIFY_PROMPT = """
You are a resale appraisal assistant. Examine the attached photo (and optional barcode)
and identify the exact sellable item so we can search eBay, Mercari, Poshmark, Depop,
and Facebook Marketplace for comparable sold listings.

Return ONLY valid JSON matching this schema:
{
  "title": "Concise human-readable item title",
  "brand": "Brand or null",
  "model": "Model/edition or null",
  "category": "Category or null",
  "search_query": "Best marketplace search query (brand + model + key specs)",
  "suggested_condition": "NEW | LIKE_NEW | GOOD | FAIR | PARTS",
  "confidence": 0.0,
  "clarifying_chips": ["up to 3 short refinement options like '256GB', 'With box', 'Size 10'"]
}
""".strip()


async def identify_item_with_gemini(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    barcode: Optional[str] = None,
    hint: Optional[str] = None,
) -> IdentificationResult:
    if not settings.has_gemini:
        if settings.allow_mock_fallback:
            logger.warning("GEMINI_API_KEY not configured; returning mock identification.")
            return _mock_identification(barcode=barcode, hint=hint)
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    from google import genai
    from google.genai import types

    safe_mime = mime_type if mime_type and mime_type.startswith("image/") else "image/jpeg"
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = _IDENTIFY_PROMPT
    if barcode:
        prompt += f"\nDetected barcode (UPC/EAN/ISBN): {barcode}"
    if hint:
        prompt += f"\nUser hint: {hint}"

    candidate_models = [settings.gemini_model]
    for fallback in ("gemini-3.5-flash", "gemini-2.5-flash-lite"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    response = None
    last_exc: Exception | None = None
    for model_name in candidate_models:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=safe_mime),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.1,
                    ),
                )
                break
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                    logger.warning("Gemini model %s busy (attempt %d): %s", model_name, attempt + 1, exc)
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue
                break
        if response is not None:
            break

    if response is None:
        raise last_exc or RuntimeError("All Gemini models were unavailable.")

    raw_text = (response.text or "").strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").strip()
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()
    if not raw_text:
        raise RuntimeError(f"Gemini ({settings.gemini_model}) returned an empty response.")

    data = json.loads(raw_text)
    raw_condition = str(data.get("suggested_condition", "GOOD")).upper()
    condition = (
        ItemCondition(raw_condition)
        if raw_condition in ItemCondition._value2member_map_
        else ItemCondition.GOOD
    )
    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0.5))))
    except (TypeError, ValueError):
        confidence = 0.5

    return IdentificationResult(
        title=data.get("title") or hint or "Unidentified Item",
        brand=data.get("brand"),
        model=data.get("model"),
        category=data.get("category"),
        search_query=data.get("search_query") or data.get("title") or hint or "used item",
        suggested_condition=condition,
        confidence=confidence,
        clarifying_chips=[str(c) for c in (data.get("clarifying_chips") or [])][:3],
        used_mock=False,
    )


async def read_barcode_with_gemini(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
) -> Optional[str]:
    """Extract UPC/EAN/ISBN digits from a barcode photo using Gemini Vision."""
    if not settings.has_gemini:
        return None

    from google import genai
    from google.genai import types

    safe_mime = mime_type if mime_type and mime_type.startswith("image/") else "image/jpeg"
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "Read the barcode (UPC, EAN, or ISBN) in this image. "
        "Return ONLY valid JSON: {\"barcode\": \"digits only or null\"}."
    )

    candidate_models = [settings.gemini_model]
    for fallback in ("gemini-3.5-flash", "gemini-2.5-flash-lite"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=safe_mime),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
            )
            raw_text = (response.text or "").strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.strip("`").strip()
                if raw_text.lower().startswith("json"):
                    raw_text = raw_text[4:].strip()
            data = json.loads(raw_text)
            val = data.get("barcode")
            if val:
                digits = "".join(ch for ch in str(val) if ch.isdigit())
                if len(digits) >= 8:
                    return digits
            return None
        except Exception as exc:
            logger.warning("Gemini barcode read failed on %s: %s", model_name, exc)
            continue
    return None


def _mock_identification(
    barcode: Optional[str] = None,
    hint: Optional[str] = None,
) -> IdentificationResult:
    label = hint.strip() if hint else "Sony WH-1000XM4 Wireless Headphones"
    query = barcode if barcode else label
    return IdentificationResult(
        title=label if not barcode else f"Item (Barcode {barcode})",
        brand=None if barcode else "Sony",
        model=None if barcode else "WH-1000XM4",
        category="Electronics",
        search_query=query,
        suggested_condition=ItemCondition.GOOD,
        confidence=0.68,
        clarifying_chips=["With carrying case", "Black", "Silver"],
        used_mock=True,
    )
