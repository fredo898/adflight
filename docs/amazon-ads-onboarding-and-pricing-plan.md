# AdFlight — Amazon Ads Onboarding, SERP MP4 MCP Sync & $1/mo Pricing Blueprint

Consolidated architecture & business plan synced into the `adflight` repository (`fredo898/adflight`).

---

## 1. Core Product Workflow (Ads-Only — Never Touches SP-API)
1. **SERP Ad & MP4 Video Discovery (Pay-Per-Scrape Tokens):** Because Amazon's official Ad Library does not exist for the US marketplace, AdFlight scrapes Amazon SERP pages, extracts direct playable Sponsored Brands Video `.mp4` URLs (`productVideoOptimized.mp4`), deduplicates and cleans them, and syncs them immediately to any connected LLM via the **AdFlight MCP server (`/mcp` → `list_scraped_video_mp4s`)**.
2. **1-Button Amazon Ads Onboarding (`POST /api/v1/amazon/connect/start` & `/complete`):**
   - **Day 1 (Launch → ~150–300 sellers):** Uses **DataDoe** (`datadoe.com`) branded approval tokens (proven in production with Rivit Rocket) for instant 1-click seller onboarding and bidirectional Amazon Ads sync—zero SP-API audit, zero Partner Network delay.
   - **1,000+ Seller Scale Migration:** Wrapped behind AdFlight's `AMAZON_ADS_PROVIDER=datadoe|direct` adapter so when DataDoe row volume crosses `~$1,000–$1,500/mo`, you flip to your agency's **Direct Amazon Ads API (Login with Amazon)** OAuth 2.0 app without rewriting your UI or business logic.
3. **Sponsored Brands Video Publishing:** Two-stage upload via Amazon's **Creative Asset Library API** (`assetId`) + **Sponsored Brands v4** (`brandEntityId`), with 365-day token expiry tracking.

---

## 2. Pricing & 80%-Margin Token Metering (`GET /api/v1/billing/summary`)

- **Base Platform Access:** **`$1/month`** *(recommended `$12/year` or bundled on combined invoice so Stripe's `$0.30` fixed fee never erodes a standalone `$1` charge)*.
- **Strict Metering Policy:** Usage tokens (`1 token = $0.10`) are **ONLY** charged for:
  1. **Scraping** (`scrape_keyword` = **10 tokens / `$1.00`**, `scrape_video_pull` = **15 tokens / `$1.50`**)
  2. **Producing Video Assets** (`video_asset_standard` 15s = **50 tokens / `$5.00`**, `video_asset_premium` 30s = **150 tokens / `$15.00`**)
- **Everything Else = 0 Tokens (Included in `$1/mo`):** Static Sponsored Brand/Display banners, copywriting, Talk-to-Ad advisor, AI Strategist, shareable approval links, brand/agency discussions, MCP video syncing, and Amazon Ads publishing.
- **80%+ Net Gross Margin Formula:** Retail price is set at **~6× raw COGS**, clearing **≥80% net gross margin** even after ~3.5% blended Stripe processing fees on prepaid usage packs (`$20 / $50 / $100`).

---

## 3. Amazon Ads API Documentation Quick Reference (For Direct Migration)
- **Official Portal:** `https://advertising.amazon.com/API/docs/en-us/`
- **Amazon Ads API v1 (Unified):** `https://advertising.amazon.com/API/docs/en-us/reference/amazon-ads/overview`
- **CloudFront OpenAPI JSON/YAML Specs:** `d1y2lf8k3vrkfu.cloudfront.net/openapi/en-us/...` and `dtrnk0o2zy01c.cloudfront.net/openapi/...`
- **Official Postman Collections:** `https://github.com/amzn/ads-advanced-tools-docs`
- **Regional LwA OAuth Consent URLs (`scope=advertising::campaign_management`):**
  - NA: `https://www.amazon.com/ap/oa` → Token: `https://api.amazon.com/auth/o2/token` → API: `https://advertising-api.amazon.com`
  - EU: `https://eu.account.amazon.com/ap/oa` → Token: `https://api.amazon.co.uk/auth/o2/token` → API: `https://advertising-api-eu.amazon.com`
  - FE: `https://apac.account.amazon.com/ap/oa` → Token: `https://api.amazon.co.jp/auth/o2/token` → API: `https://advertising-api-fe.amazon.com`
- **Compliance Boundary:** Keep SERP scraping infrastructure completely isolated from your agency Amazon Ads Partner Network credentials and DataDoe OAuth tokens.
