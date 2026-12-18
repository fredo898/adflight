# DataDoe Integration Guide — Pushing Creatives to Amazon Ads

AdFlight intentionally delegates **Amazon Ads API OAuth (Login with Amazon), profile routing, Seller/Vendor Central unification, and API rate-limit handling** to **[DataDoe](https://www.datadoe.com/)**.

Because DataDoe acts as the authenticated data and action layer between AdFlight and Amazon (via REST API or [DataDoe's Amazon MCP layer](https://www.datadoe.com/connect/amazon/mcp)), AdFlight never needs raw Amazon LWA refresh tokens or full-account write privileges. It only passes **pre-validated, stakeholder-approved creative packages** to DataDoe and reads back **campaign & profitability telemetry**.

---

## 1. End-to-End Architecture: How Creatives Reach Amazon via DataDoe

Amazon Ads does **not** accept raw image or video bytes directly on ad-creation endpoints. Every creative upload follows a **two-stage pipeline** orchestrated through DataDoe:

```mermaid
sequenceDiagram
    participant Studio as AdFlight AI Studio
    participant Review as Brand & Agency Review Room
    participant Gate as AdFlight Compliance Gate
    participant DD as DataDoe Action Layer
    participant AmznAssets as Amazon Creative Asset Library
    participant AmznAds as Amazon Ads API (SB v4 / SD / SP Video)

    Studio->>Gate: Generate creative + pre-moderation check
    Gate->>Review: Pass compliance score & warnings
    Review->>DD: POST /api/v1/datadoe/publish (require_approval=true)
    Note over DD: Approval-gated preview & audit log
    DD->>AmznAssets: Stage 1: Upload & Register (POST /assets/upload -> /assets/register)
    AmznAssets-->>DD: Return tokenized assetId (amzn1.assetlibrary.asset1...:version_v1)
    DD->>AmznAds: Stage 2: Attach assetId to SB v4 / SD / SP Video ad
    AmznAds-->>DD: Return amazonAdId + moderationStatus (PENDING_REVIEW)
    DD-->>Studio: Return datadoeJobId & audit receipt
    DD->>Studio: Sync CTR / CVR / ROAS + SP-API profit telemetry
```

---

## 2. Minimal Delegated Amazon Access Needed in DataDoe

Configure your DataDoe Amazon connection with only the narrow capabilities required for creative deployment and split-test attribution:

| Capability | Underlying Amazon Ads Scope / Layer | Used For |
| :--- | :--- | :--- |
| **Asset Library Write** | `advertising::creative_assets:write` (`POST /assets/upload`, `POST /assets/register`) | Upload images, brand logos, and MP4 videos to obtain versioned `assetId` tokens |
| **Asset Library Search** | `advertising::creative_assets:read` (`POST /assets/search`) | Reuse existing brand logos and approved ASIN imagery without re-uploading |
| **Sponsored Brands Creative Sync** | `advertising::sponsored_brands:v4` (`POST /sb/v4/ads`, `/sb/ads/creatives/brandVideo`) | Push Product Collection custom images, headlines, and Sponsored Brands Video ads |
| **Sponsored Display Creative Sync** | `advertising::sponsored_display:creatives` (`POST /sd/creatives`) | Push SD custom lifestyle images and video creatives (`IMAGE` / `VIDEO`) |
| **Sponsored Products Video Sync** | `advertising::sponsored_products:video` | Attach 1–5 feature-isolated silent videos per ASIN using Amazon naming rules |
| **Campaign & Profit Telemetry Read** | `advertising::campaign_reporting:read` (+ optional DataDoe SP-API link) | Sync Variant A vs. B impressions, CTR, CVR, ROAS, and contribution margin |

---

## 3. Two-Stage Amazon Ads Payload Contracts Executed via DataDoe

When you call AdFlight's `POST /api/v1/datadoe/publish`, [`backend/app/services/datadoe_service.py`](../backend/app/services/datadoe_service.py) builds a structured two-stage payload so DataDoe can execute Stage 1 (Asset Library registration) and Stage 2 (Ad/Creative attachment) cleanly with an approval-gated preview.

### Stage 1 — Creative Asset Library Registration

Before creating or updating any ad, DataDoe uploads the binary media and registers it in Amazon's Creative Asset Library (or invokes DataDoe's `AMAZON_ADS_ASSETS_ADD` action):

1. `POST /assets/upload` — Request pre-signed upload URL & upload image (`JPEG`/`PNG`, ≤5 MB) or video (`MP4`, H.264, ≤500 MB).
2. `POST /assets/register` — Register metadata (`assetType`, `assetSubTypeList`, `associatedSubEntityList`, and ASIN tags) to receive a versioned token:
   ```text
   amzn1.assetlibrary.asset1.50f4f804724369db5e5c2f4762a0bf5b:version_v1
   ```

### Stage 2A — Sponsored Brands (Product Collection & Brand Video, v4)

Requires vendor headers `Content-Type: application/vnd.sbadresource.v4+json` (or `application/vnd.sbAdCreativeResource.v4+json`).

**Sponsored Brands Product Collection (Custom Image + Headline + Logo):**
```json
{
  "ads": [
    {
      "name": "Everleaf 28L Pack — Lifestyle Variant B",
      "state": "ENABLED",
      "adGroupId": "dd_adg_brand_hero",
      "landingPage": {
        "pageType": "STORE",
        "url": "https://www.amazon.com/stores/everleaf"
      },
      "creative": {
        "asins": ["B0EVR1PACK"],
        "brandName": "Everleaf Outdoor Gear",
        "brandLogoAssetId": "amzn1.assetlibrary.asset1.logo_everleaf:version_v1",
        "headline": "Built for the Wild. Made for You.",
        "customImages": [
          {
            "assetId": "amzn1.assetlibrary.asset1.hiker_hero_b:version_v1",
            "crop": { "top": 0, "left": 0, "width": 1200, "height": 628 }
          }
        ]
      }
    }
  ]
}
```

**Sponsored Brands Video (`/sb/v4/ads/brandVideo`):**
```json
{
  "ads": [
    {
      "name": "Everleaf 28L — Trail Durability 15s",
      "state": "ENABLED",
      "adGroupId": "dd_adg_sbv_exact",
      "landingPage": {
        "pageType": "STORE",
        "url": "https://www.amazon.com/stores/everleaf"
      },
      "creative": {
        "asins": ["B0EVR1PACK"],
        "brandName": "Everleaf Outdoor Gear",
        "brandLogoAssetId": "amzn1.assetlibrary.asset1.logo_everleaf:version_v1",
        "headline": "Built for the Wild. Made for You.",
        "videoAssetIds": [
          "amzn1.assetlibrary.asset1.50f4f804724369db5e5c2f4762a0bf5b:version_v1"
        ]
      }
    }
  ]
}
```

### Stage 2B — Sponsored Display Creatives (`/sd/creatives`)

Sponsored Display automatically injects real-time Amazon pricing, Prime badges, star ratings, and CTA buttons—so the uploaded `assetId` must contain **zero text overlays, logos, or fake buttons**.

```json
{
  "adGroupId": "dd_adg_sd_retarget",
  "creativeType": "IMAGE",
  "properties": {
    "headline": "Built for the Wild. Made for You.",
    "brandLogo": {
      "assetId": "amzn1.assetlibrary.asset1.logo_everleaf:version_v1"
    },
    "customImage": {
      "assetId": "amzn1.assetlibrary.asset1.hiker_hero_b:version_v1"
    }
  }
}
```

### Stage 2C — Sponsored Products Video (1–5 Feature Videos per ASIN)

For Amazon's multi-video Sponsored Products update (1–5 feature-isolated, silent-first videos per ASIN where Amazon dynamically displays up to 3 contextual thumbnails), AdFlight auto-generates compliant feature filenames and metadata for DataDoe:

```json
{
  "adGroupId": "dd_adg_sp_video",
  "asin": "B0EVR1PACK",
  "videoFeatureSlots": [
    {
      "featureFocus": "Waterproof Recycled Shell Test",
      "canonicalFilename": "ASIN_B0EVR1PACK_Waterproof-Recycled-Shell.mp4",
      "videoAssetId": "amzn1.assetlibrary.asset1.sp_feat_01:version_v1",
      "audioStrippedSilentFirst": true,
      "productFrameCoveragePct": 62,
      "containsSyntheticHuman": false
    }
  ]
}
```

---

## 4. Approval Guardrail & Safe Write Flow

To prevent unreviewed AI drafts from ever hitting a live Amazon Ads account:

1. **Pre-Moderation Check (`POST /api/v1/studio/compliance-check`)** — Verifies headline length (`≤50` chars), bans ALL CAPS and prohibited promo claims (`"best seller"`, `"cheapest"`, `"sale ends today"`), and validates image/video technical checklists.
2. **Brand & Agency Sign-Off (`Creative Reviews`)** — Stakeholders annotate the creative canvas and post an `"approved"` decision, setting `creative.approval_status = "approved"`.
3. **Guarded Push (`POST /api/v1/datadoe/publish` with `"require_approval": true`)** — Rejects unapproved creatives with `409 Conflict`; for approved creatives, sends the canonical two-stage package to DataDoe and stores the immutable `DataDoePushLog` audit trail.
4. **DataDoe Preview & Commit** — In live mode (`DATADOE_MODE=live`), DataDoe previews the Amazon Ads mutation before committing and returns a `jobId` + `amazonCreativeId` for moderation tracking.

---

## 5. Environment Configuration

Copy `.env.example` to `.env` and set your DataDoe credentials when ready to switch from Sandbox to Live:

```env
DATADOE_MODE=live
DATADOE_API_URL=https://api.datadoe.io/v1
DATADOE_API_KEY=dd_live_xxxxxxxxxxxx
DATADOE_ACCOUNT_ID=dd_acct_xxxxxxxxxxxx
```

> **Using DataDoe MCP alongside AdFlight?** You can point Claude, Cursor, or Antigravity at [DataDoe's MCP server](https://www.datadoe.com/connect/amazon/mcp) to inspect live SP-API inventory/profitability, while AdFlight handles the structured creative library, Brand/Agency visual annotation threads, and OpenAPI publishing pipeline.
