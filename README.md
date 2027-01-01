# WorthIt — Thrift & Resale Photo-to-Value App

WorthIt lets you take a photo of an item (with optional on-device barcode detection), identifies it with **Gemini Vision**, and returns resale value estimates and net payout breakdowns across **eBay, Mercari, Poshmark, Facebook Marketplace, and Depop**.

## Project Layout

- `backend/` — FastAPI proxy service
  - `POST /v1/estimate` — Accepts a photo + optional barcode/condition/hint/marketplaces, runs Gemini Vision, queries comps, trims outliers (IQR), and computes net payouts.
  - `GET /v1/comps` — Fast re-query when changing condition or tapping a clarifying chip without re-uploading the photo.
  - `GET /v1/marketplaces` — Baseline seller fee rules.
  - `GET /health` — Health check.
- `android/` — Kotlin + Jetpack Compose (Material 3) Android app
  - CameraX capture + gallery import + ML Kit barcode scan
  - Valuation screen with Low / Median / High range, condition filter chips, clarifying chips, marketplace net payout breakdown, and comps list
  - Room database for saved scan history

## 1. Run the Backend Locally

```bash
cd Applications/SnapVal/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY (and optional EBAY_CLIENT_ID / EBAY_CLIENT_SECRET)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Without API keys set, `ALLOW_MOCK_FALLBACK=true` lets you test the entire flow end-to-end with realistic deterministic mock responses.

## 2. Run the Backend Tests

```bash
cd Applications/SnapVal/backend
pytest
```

## 3. Open & Run the Android App

1. Open `Applications/SnapVal/android/` in **Android Studio** (Ladybug or newer).
2. Let Gradle sync (it will download the Android Gradle Plugin, Compose, CameraX, ML Kit, Retrofit, and Room).
3. In `android/app/build.gradle.kts`, `API_BASE_URL` defaults to `http://10.0.2.2:8000/` (which points to your Mac's `localhost:8000` from the Android Emulator). For a physical phone on Wi-Fi, replace it with your Mac's LAN IP (e.g. `http://192.168.1.42:8000/`).
4. Run on an emulator or device.

## Marketplace Data Notes

- **Live eBay active listings** are supported directly via `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` (eBay Browse API).
- **Mercari, Poshmark, Facebook Marketplace, and Depop** do not offer open public search APIs; swap in licensed sold-comp providers or partner feeds inside `backend/app/marketplaces.py` when moving to production.
- **Fee rules** in `backend/app/models.py` are baseline approximations and should be verified/updated as marketplaces adjust seller fee schedules.
