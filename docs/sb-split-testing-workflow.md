# Sponsored Brands (SB v4) Campaign Structure, Image Upload & Split-Testing Workflow

This specification defines how AdFlight audits an Amazon Sponsored Brands (SB) account structure, uploads custom images into campaigns, tracks live `adId`-level A/B split-test progress, and hosts creative discussions right inside each test.

---

## 1. End-to-End SB v4 Workflow

```mermaid
flowchart LR
    A["1. Structure Audit\nPOST /sb/v4/campaigns/list\nPOST /sb/v4/adGroups/list\nPOST /sb/v4/ads/list"] --> B["2. Asset Registration\nPOST /assets/upload\nPOST /assets/register\n-> customImageAssetId"]
    B --> C["3. Launch A/B Variants\nPOST /sb/v4/ads/*\nSame adGroupId (shared keywords/bids)\nUnique adId per Variant"]
    C --> D["4. Moderation & Progress Sync\nPOST /reporting/reports\nadProduct=SPONSORED_BRANDS\ncreativeType=all + adId metrics"]
    D --> E["5. In-Test Discussion & Action\nBrand + Agency + AI thread\nPause Loser / Scale Winner"]
```

---

## 2. Step-by-Step Breakdown

### Step 1 — Audit Existing Sponsored Brands Structure
Before uploading creatives, AdFlight inspects the account hierarchy to confirm SB v4 readiness:
- **Hierarchy**: `Profile` → `Campaign` → `Ad Group` (shared keywords & bids) → `Ads` (individual creative variants).
- **Critical Compatibility Check**: Only **SB v4 multi-ad-group campaigns** support attaching multiple creative variants in the same ad group and reporting metrics at the `adId` level. Legacy SB v3/v2 campaigns must be flagged so AdFlight either clones their keyword targets into a clean SB v4 campaign or warns the team before testing.
- **Endpoints Used**:
  - `POST /sb/v4/campaigns/list`
  - `POST /sb/v4/adGroups/list`
  - `POST /sb/v4/ads/list`

### Step 2 — Upload & Register Custom Images (Amazon Asset Library)
Amazon does not accept raw image bytes on ad-creation endpoints:
1. Validate locally against Amazon SB specs (`>=1200x628`, `1.91:1`, `<=5 MB`, JPEG/PNG, zero embedded text/logos/borders; brand logo `>=400x400`, `<=1 MB`).
2. Upload & register via `POST /assets/upload` → `POST /assets/register` to obtain versioned tokens:
   - `brandLogoAssetId`: `amzn1.assetlibrary.asset1.<logo_uuid>:version_v1`
   - `customImageAssetId`: `amzn1.assetlibrary.asset1.<image_uuid>:version_v1`

### Step 3 — Attach Variant A & Variant B Inside the Same SB v4 Ad Group
Create two (or more) ads inside the **exact same `adGroupId`** so both variants compete on identical keywords, match types, and bids — isolating the creative image/headline as the sole test variable:
- Each variant receives a unique **`adId`** (e.g. `SplitTest_CustomImage_A` vs. `SplitTest_CustomImage_B`).
- Track Amazon creative moderation status per `adId` (`PENDING_REVIEW` → `APPROVED` / `REJECTED` with exact rejection reasons).

### Step 4 — Track Split-Test Progress (`adId`-Level Reporting)
Request daily/rolling reports from Amazon Ads Reporting v3 (`POST /reporting/reports`):
- `adProduct`: `"SPONSORED_BRANDS"`
- `reportType`: `"ads"`
- **`creativeType`: `"all"`** *(mandatory — omitting this drops SB v4 multi-ad-group data)*
- Metrics: `campaignId`, `adGroupId`, `adId`, `impressions`, `clicks`, `cost`, `purchases7d`, `sales7d`
- Join each `adId` back to its `customImageAssetId` via `POST /sb/v4/ads/list` to compute live **progress toward statistical confidence**, CTR/CVR/ROAS lift, and impression parity.

### Step 5 — Discuss & Decide Inside the Test
Every active split test includes a dedicated **in-test discussion thread** (Brand + Agency + AI Strategist) anchored directly to the live Variant A vs. Variant B numbers — letting teams comment on why a visual is winning, log decisions, pause the losing `adId`, or spin up Variant C directly from the test.

---

## 3. What We Need From You to Connect Live SB Accounts

| Requirement | Needed For |
| :--- | :--- |
| **Amazon Ads Account Access** (via your DataDoe API key + `accountId`, or direct LWA `client_id` / `client_secret` / `refresh_token`) | Authenticating read/write calls to SB v4 & Reporting v3 |
| **Target `profileId` + Marketplace** (e.g., US `amazon.com`) | Scoping campaign structure audit & uploads to the right store |
| **Brand Entity ID & Approved `brandLogoAssetId`** (or brand logo file + Brand Store URL) | Mandatory fields on every Sponsored Brands v4 ad payload |
| **Minimum Sample-Size Threshold** (e.g., `2,500+ impressions` or `14 days` per variant before calling a winner) | Controlling the split-test progress bar & winner alert rules |
