# WorthIt — Master Reference & Info Sheet

> **Security note:** Never write raw passwords, GitHub tokens, or API keys in plain-text docs. Local secrets live in `backend/.env` (ignored by Git). Cloud secrets live in **Render → Environment**.

---

## 1. Where Everything Lives on Your Mac

Project root:
`/Users/chrispipkin/Documents/Local_AI/Applications/SnapVal/`

| Path | What it is |
| :--- | :--- |
| `backend/` | FastAPI server (Gemini Vision, barcode reader, pricing engine, web app) |
| `backend/.env` | **Your local secrets** (`GEMINI_API_KEY`, optional `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET`) — *never committed to Git* |
| `backend/.env.example` | Template showing all environment variables |
| `backend/app/main.py` | API routes (`/`, `/health`, `/v1/estimate`, `/v1/comps`, `/v1/barcode`, `/v1/marketplaces`) |
| `backend/app/vision.py` | Gemini Vision item ID + barcode reading + retry/fallback models |
| `backend/app/marketplaces.py` | eBay Browse API + Gemini/Google Search resale comps fallback |
| `backend/app/pricing.py` | IQR outlier trimming, condition multipliers, net payout calculator |
| `backend/app/models.py` | Data schemas & marketplace fee rules (eBay, Mercari, Poshmark, FB Marketplace, Depop) |
| `backend/app/static/index.html` | Mobile web app (PWA) for **Android & iPhone** |
| `backend/app/static/manifest.json` | Web app home-screen config |
| `backend/app/static/icon.svg` | Web app icon |
| `backend/Dockerfile` | Container build used by Render |
| `backend/tests/test_pricing_and_api.py` | Unit tests |
| `android/` | Native Android Kotlin + Jetpack Compose app |
| `android/app/build.gradle.kts` | Android config & default `API_BASE_URL` |
| `android/app/src/main/java/com/snapval/app/` | Android screens (`CameraScreen`, `ValuationScreen`, `HistoryScreen`), `MainViewModel`, Room DB, Retrofit API |
| `android/app/src/main/res/drawable/` | Custom WorthIt adaptive launcher icon (`ic_launcher_*.xml`) |
| `.github/workflows/build-android.yml` | GitHub Actions cloud builder for `WorthIt-debug-apk` |
| `render.yaml` | Render Blueprint deployment config |
| `.gitignore` | Keeps `.env`, `.venv`, and build outputs out of GitHub |
| `README.md` | Quick-start README |

*(Folder name is still `SnapVal` so paths and `.venv` stay intact; the app name shown everywhere is **WorthIt**.)*

---

## 2. Live URLs & Websites Used

| Service | URL | What it does |
| :--- | :--- | :--- |
| **Live WorthIt Web App (Android & iPhone)** | `https://worthit-backend-zva7.onrender.com` | Public HTTPS app & API (works anywhere on cellular or Wi-Fi) |
| **Health Check** | `https://worthit-backend-zva7.onrender.com/health` | Quick check that the server is awake (`{"status":"ok"}`) |
| **GitHub Repository (Private)** | `https://github.com/pipchris7276-cell/worthit` | Stores all source code |
| **GitHub Actions (APK Builder)** | `https://github.com/pipchris7276-cell/worthit/actions` | Builds & downloads `WorthIt-debug-apk` for Android |
| **GitHub Tokens** | `https://github.com/settings/tokens/new` | Create a Personal Access Token (`repo` + `workflow`) if Terminal ever asks again |
| **Render Dashboard** | `https://dashboard.render.com` | Hosts the live backend & holds cloud environment variables |
| **Google AI Studio (Gemini API)** | `https://aistudio.google.com/apikey` | Manage/rotate your `GEMINI_API_KEY` |
| **eBay Developers Program** *(optional)* | `https://developer.ebay.com/` | Get Production `EBAY_CLIENT_ID` & `EBAY_CLIENT_SECRET` for live eBay listings |

---

## 3. Accounts & Logins

| Service | Account / Username | Secret / Key Location |
| :--- | :--- | :--- |
| **GitHub** | `pipchris7276-cell` | GitHub login + Personal Access Token (`worthit`) |
| **Render** | Signed in with GitHub (`pipchris7276-cell`) | Cloud env vars in **worthit-backend → Environment** |
| **Google AI Studio** | Your Google account | `GEMINI_API_KEY` in `backend/.env` & Render Environment |
| **eBay Developers** *(optional)* | Your eBay account | `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET` in `backend/.env` & Render Environment |

**Current Gemini model:** `gemini-3.5-flash-lite` (with automatic retry/fallback to `gemini-3.5-flash` and `gemini-2.5-flash-lite`).

---

## 4. Common Commands

### Run backend locally on your Mac
```bash
cd /Users/chrispipkin/Documents/Local_AI/Applications/SnapVal/backend
.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Run backend unit tests
```bash
cd /Users/chrispipkin/Documents/Local_AI/Applications/SnapVal/backend
.venv/bin/pytest -q
```

### Push code updates (auto-updates Render + rebuilds Android APK)
```bash
cd /Users/chrispipkin/Documents/Local_AI/Applications/SnapVal
git add .
git commit -m "Describe your change"
git push
```

### Transfer a newly downloaded `app-debug.apk` to Android over Wi-Fi
```bash
python3 -m http.server 8081 --directory ~/Downloads
```
Then open `http://YOUR_MAC_IP:8081/app-debug.apk` in Chrome on your phone (find `YOUR_MAC_IP` with `ipconfig getifaddr en0`). Press `Ctrl+C` when finished.

---

## 5. Free-Tier Notes
- **Render Free Tier:** Sleeps after ~15 minutes idle — the first scan after a break takes ~30 seconds to wake up, then it's fast.
- **Android APK:** Built free on GitHub Actions (`WorthIt-debug-apk`), installed directly without Google Play (\$25).
- **iPhone:** Install free from Safari (`https://worthit-backend-zva7.onrender.com` → **Share → Add to Home Screen**), avoiding the \$99/year Apple Developer fee.
- **Costs:** \$0 total for hosting, builds, and apps (just stay within your Gemini API free/usage tier).
