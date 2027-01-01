from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=False)


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    ebay_client_id: str = os.getenv("EBAY_CLIENT_ID", "").strip()
    ebay_client_secret: str = os.getenv("EBAY_CLIENT_SECRET", "").strip()
    ebay_env: str = os.getenv("EBAY_ENV", "PRODUCTION").strip().upper()
    discogs_token: str = os.getenv("DISCOGS_TOKEN", "").strip()
    worthit_passcode: str = os.getenv("WORTHIT_PASSCODE", "").strip()
    daily_scan_limit: int = int(os.getenv("DAILY_SCAN_LIMIT", "30"))
    enable_search_grounding: bool = os.getenv("ENABLE_SEARCH_GROUNDING", "false").lower() in {
        "1",
        "true",
        "yes",
    }
    allow_mock_fallback: bool = os.getenv("ALLOW_MOCK_FALLBACK", "true").lower() in {
        "1",
        "true",
        "yes",
    }
    port: int = int(os.getenv("PORT", "8000"))

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key and not self.gemini_api_key.startswith("your_"))

    @property
    def has_ebay(self) -> bool:
        return bool(self.ebay_client_id and self.ebay_client_secret)

    @property
    def has_discogs(self) -> bool:
        return bool(self.discogs_token)


settings = Settings()
