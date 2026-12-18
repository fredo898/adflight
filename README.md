# AdFlight — Amazon Sponsored Ads Creative Platform

> Open-source Amazon Sponsored Ads intelligence, creative studio, brand/agency review room, and **DataDoe** publishing pipeline — built with **Next.js 15**, **FastAPI**, and **OpenAPI 3.1**.

[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1-0A5C36?style=flat-square)](docs/openapi.json)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.12-063B23?style=flat-square)](backend/)
[![Next.js](https://img.shields.io/badge/Next.js-React%2019-137A4B?style=flat-square)](frontend/)
[![License: MIT](https://img.shields.io/badge/License-MIT-1C2421?style=flat-square)](LICENSE)

### Live Demo (Temporary Railway Hosting)

- **Creative Platform UI**: https://adflight-web-production.up.railway.app
- **Interactive Swagger OpenAPI Docs**: https://adflight-api-production.up.railway.app/docs
- **ReDoc Reference**: https://adflight-api-production.up.railway.app/redoc

---

AdFlight connects the entire Amazon Sponsored Ads creative lifecycle in one open, API-first workspace:

1. **Apify Ad Search Scraper & Cleaner (`1. Ads Library`)** — Pulls Amazon search results via Apify Actors (or raw webhook JSON), strips noisy HTML, classifies **Sponsored Brand / Sponsored Display / Sponsored Products**, deduplicates via SHA-256 hashing, and scores ad quality.
2. **Brand & Agency Asset Hub (`2. Asset Library`)** — Drag-and-drop upload for product photography, lifestyle imagery, brand logos, and Sponsored Brands Video cutdowns.
3. **Pluggable AI Creative Studio (`3. AI Studio`)** — Combines cleaned competitor reference ads, uploaded brand assets, and a creative brief to generate Amazon-policy-aware creative variants using **Google Gemini**, **OpenAI**, or **zero-key Mock Studio mode** (so anyone can test the repo immediately).
4. **In-Depth Brand & Agency Creative Reviews (`Creative Reviews`)** — Collaborative threads with **click-to-pin visual annotations (`x%, y%`)** right on the ad artwork, role badges (`Brand`, `Agency`, `Compliance`, `AI Strategist`), and approval transitions that gate publishing.
5. **DataDoe Amazon Connector & Split-Test Strategist (`4. Split Tests`)** — Because Amazon Ads API OAuth and account access are handled by **DataDoe**, AdFlight pushes approved creative packages through a clean, narrow DataDoe adapter and syncs Variant A vs. Variant B performance (**CTR, CVR, ROAS, statistical confidence**) into an **AI Strategist** Q&A panel.

---

## Architecture

```mermaid
flowchart LR
    Apify["Apify Amazon Scraper"] --> Cleaner["FastAPI Normalizer & Dedup"]
    Cleaner --> AdsDB[("Ads Library")]
    Brand["Brand & Agency Uploads"] --> AssetsDB[("Asset Library")]
    AdsDB --> Studio["Pluggable AI Studio\n(Gemini / OpenAI / Mock)"]
    AssetsDB --> Studio
    Studio --> Review["Brand & Agency Review Room\n(Pinned Canvas Comments & Sign-Off)"]
    Review --> DataDoe["DataDoe Connector\n(Delegated Amazon Ads API)"]
    DataDoe --> Amazon["Amazon Sponsored Ads"]
    DataDoe --> Split["Split Test Telemetry\n(CTR / CVR / ROAS)"]
    Split --> Strategist["AI Strategist"]
```

---

## Quick Start (Zero API Keys Required)

AdFlight ships with a seeded demo workspace (**Everleaf Outdoor Gear**, **Nexora Workspace**, **Verde Fuel**) plus Mock AI & DataDoe Sandbox modes so contributors and reviewers can explore every feature locally in under 60 seconds.

### Option A — Docker Compose (Recommended)

```bash
cp .env.example .env
docker compose up --build
```

- **Creative Platform UI**: http://localhost:3000
- **Interactive Swagger API Docs**: http://localhost:8000/docs
- **ReDoc Reference**: http://localhost:8000/redoc
- **Raw OpenAPI 3.1 Schema**: http://localhost:8000/openapi.json (also committed at [`docs/openapi.json`](docs/openapi.json))

### Option B — Local Development

**1. Start FastAPI Backend**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**2. Start Next.js Frontend**

```bash
cd frontend
npm install
npm run dev
```

---

## Open REST API Overview

Browse the full machine-readable contract directly in GitHub at [`docs/openapi.json`](docs/openapi.json) or regenerate it after editing schemas with:

```bash
cd backend && python scripts/export_openapi.py
```

| Module | Method & Path | Purpose |
| :--- | :--- | :--- |
| **System** | `GET /api/v1/workspace` | Workspace credit balance, provider status, and counts |
| **Ads Library** | `GET /api/v1/ads` | Query cleaned Amazon Sponsored Ads by type or keyword |
| **Apify Pipeline** | `POST /api/v1/ads/scrape` | Trigger live or simulated Apify scrape + normalizer |
| **Apify Webhook** | `POST /api/v1/ads/ingest-apify` | Ingest raw Apify JSON dataset payloads directly |
| **Asset Library** | `POST /api/v1/assets/upload` | Multipart upload for product photos & video cutdowns |
| **AI Studio** | `POST /api/v1/studio/generate` | Generate variants via `mock`, `gemini`, or `openai` (SB, SD, SBV & SP 1-Feature Video) |
| **Amazon Policy** | `GET /api/v1/studio/amazon-guidelines` | Official Amazon Ads creative specs (SB, SD, SBV & SP Multi-Video) |
| **Pre-Moderation** | `POST /api/v1/studio/compliance-check` | Validate headlines, claims, ≥50% video framing & `ASIN_` filenames before upload |
| **Reviews** | `POST /api/v1/discussions` | Open a Brand & Agency creative review thread |
| **Annotations** | `POST /api/v1/discussions/{id}/messages` | Post replies, pinned `(x, y)` annotations, or approvals |
| **DataDoe Push** | `POST /api/v1/datadoe/publish` | Push approved creatives to Amazon Ads via DataDoe |
| **Split Tests** | `POST /api/v1/split-tests/{id}/sync-datadoe` | Pull refreshed CTR / CVR / ROAS telemetry |
| **Talk to Ad** | `POST /api/v1/ads/{id}/chat` | Chat directly with a Sponsored Ad + your Asset Library to plan & re-engineer a winning creative |
| **SB v4 Audit** | `GET /api/v1/split-tests/sb-structure` | Audit Sponsored Brands v4 multi-ad groups vs legacy v3 campaigns |
| **Upload to Test** | `POST /api/v1/split-tests/{id}/upload-creative` | 1-click upload a creative from AI Studio straight into an SB v4 split test |
| **In-Test Thread** | `POST /api/v1/split-tests/{id}/comments` | Discuss Variant A vs B & log pause/scale decisions directly inside the split test |
| **AI Strategist** | `POST /api/v1/split-tests/strategist` | Analyze lift drivers and recommend next A/B tests |

---

## Connecting Live Apify, Gemini/OpenAI & DataDoe

Copy `.env.example` to `.env` and populate only the integrations you want to run live:

```env
# Apify live scraping
APIFY_API_TOKEN=apify_api_xxx
APIFY_AMAZON_ADS_ACTOR_ID=junglee/amazon-crawler

# Switch AI Studio / Strategist to live Gemini or OpenAI
AI_DEFAULT_PROVIDER=gemini
GEMINI_API_KEY=AIza...
# or OPENAI_API_KEY=sk-...

# Switch DataDoe Connector from sandbox to live
DATADOE_MODE=live
DATADOE_API_URL=https://api.datadoe.io/v1
DATADOE_API_KEY=dd_live_xxx
DATADOE_ACCOUNT_ID=dd_acct_xxx
```

## Documentation & Guides

- **[Sponsored Brands v4 Split-Testing & Campaign Structure Workflow (`docs/sb-split-testing-workflow.md`)](docs/sb-split-testing-workflow.md)** — Full 5-step SB v4 hierarchy audit (`Campaign → Ad Group → Multiple Ads`), image upload (`POST /assets/register` + `POST /sb/v4/ads`), `adId`-level reporting (`creativeType: "all"`), and in-test creative discussions.
- **[Sponsored Products Video Intake, AI Optimization & API Upload Guide (`docs/sponsored-products-video-intake-and-api.md`)](docs/sponsored-products-video-intake-and-api.md)** — Amazon Ads API vs SP-API access comparison, client video intake specs (1–5 videos/ASIN, silent-first, ≥50% product frame), AI single-feature optimization pipeline, and `/assets/upload` → `/assets/register` → `/adsApi/v1/create/ads` upload guide.
- **[DataDoe Creative Push Integration Guide (`docs/datadoe-integration.md`)](docs/datadoe-integration.md)** — Two-stage Amazon Creative Asset Library (`POST /assets/upload` → `/assets/register`) + SB v4 / SD / SP Video payload contracts, DataDoe MCP/REST bridge, and approval guardrails.
- **[Amazon Creative Best Practices & AI Logic (`docs/amazon-creative-best-practices-and-ai-logic.md`)](docs/amazon-creative-best-practices-and-ai-logic.md)** — Official specs for Sponsored Brands, Sponsored Display, Sponsored Brands Video, and the Sponsored Products Multi-Video (*one feature per video*) update, plus AdFlight's 5-stage AI creative construction architecture.
- **[OpenAPI 3.1 Specification (`docs/openapi.json`)](docs/openapi.json)** — Full machine-readable API contract.

---

## Brand Palette

| Swatch | Hex | Usage |
| :--- | :--- | :--- |
| **Royal Green** | `#0A5C36` | Primary actions, active filters, winner badges |
| **Deep Forest** | `#063B23` | Navigation sidebar, module header bars |
| **Heritage Emerald** | `#137A4B` | Secondary accents, hover highlights, active nav |
| **Warm Ivory** | `#F8F6F0` | Application canvas, credit card, clean print feel |
| **Rich Charcoal** | `#1C2421` | High-contrast body typography and dark UI code blocks |

---

## Running Tests

```bash
cd backend
pytest -v
```

---

## License

Released under the [MIT License](LICENSE). Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
