# Sponsored Products Video — Client Intake, AI Optimization & Amazon Ads API Upload Guide

> **Purpose:** Blueprint for receiving raw brand footage into AdFlight, transforming it with AI into Amazon-compliant single-feature clips (1–5 videos per ASIN), and uploading them programmatically to **Sponsored Products Video** via the **Amazon Ads API**.

---

## 1. Is Amazon Ads API Easier to Get Access To Than SP-API?

**Yes — especially for a multi-brand SaaS or agency tool like AdFlight.** Both APIs use **Login with Amazon (LwA)** for OAuth 2.0, but they are completely separate ecosystems with isolated portals, credentials, and approval bars:

| Dimension | Amazon Ads API | Selling Partner API (SP-API) |
| :--- | :--- | :--- |
| **Scope** | Campaigns, Sponsored Brands/Products/Display, Creative Asset Library, Reporting | Orders, PII/Customer Shipping Data, Inventory, Catalog, Finances |
| **Access Difficulty (Multi-Brand SaaS / Agency)** | **Easier (1 day – 2 weeks).** Requires an active Amazon Ads account, business justification, and Data Protection Policy (DPP) acceptance. **No PII security audit.** | **Much Harder (weeks – months).** Third-party apps face strict Solution Provider vetting, Restricted Data Token (RDT) security audits, and annual compliance checks. |
| **Internal Single-Seller Use** | Still requires a formal Ads API application + active ad profile. | Has a lighter "Self-Developer" path *only* for your own single Seller Central account. |
| **Auth Isolation** | Separate LwA Client ID & Refresh Token (`advertising::campaign_management` scope). | Cannot reuse SP-API tokens for Ads API (or vice versa). |

**Bottom Line:** You do **not** need SP-API to build AdFlight's Sponsored Brands / Sponsored Products creative & video upload pipeline. Amazon Ads API gives you direct access to **Creative Asset Library (`/assets/*`)**, **Sponsored Brands v4 (`/sb/v4/*`)**, **Unified Ads v1 (`/adsApi/v1/*`)**, and **Reporting (`/reporting/reports`)** without SP-API's PII compliance burden.

---

## 2. Client Creative Intake Checklist (What Brands Upload to Asset Library)

Before running AI optimization, collect the following raw materials from each brand per hero ASIN:

| Requirement | Official Amazon Sponsored Products Video Spec | What to Request from Clients |
| :--- | :--- | :--- |
| **Videos per ASIN** | **1 to 5 videos** per ASIN (if >3 uploaded, Amazon dynamically rotates ≥2 by search relevance) | 1 long raw product demo (30–90s) OR 3–5 short raw clips isolating distinct features |
| **Duration** | **Minimum 6 seconds** (optimal **6–15 seconds** per single feature) | Uncut 10–30s takes showing real product-in-use (no sped-up slideshows) |
| **Resolution & Aspect** | **1920 × 1080 px (16:9)** recommended; **9:16 vertical** rolling out | Native 1080p or 4K landscape (`MP4` or `MOV`) with clean margins for safe cropping |
| **Max File Size** | **≤ 500 MB** per video | Uncompressed or high-bitrate H.264 `.mp4` / `.mov` |
| **Audio** | **No audio / Muted** (Amazon automatically strips audio tracks on upload) | No dialogue-dependent demos; every value prop must be **100% visually self-explanatory** |
| **Product Frame Share** | Product must occupy **≥ 50% of the video frame** | Tight macro / medium close-ups rather than distant wide shots |
| **Human Interaction** | Strongly encouraged (hands/person using the product) | Real hands demonstrating seal, lid, fit, durability, or setup |
| **Strictly Prohibited** | Blurry footage, static slideshows, **letterboxing/pillarboxing (black bars)**, emojis, external logos/watermarks, **360° turntable spins**, pricing/promo claims | Clean raw B-roll with **zero** TikTok/Instagram watermarks, captions, or black bars |
| **AI / Synthetic Humans** | Must disclose synthetic/AI-generated human likenesses | Flag `contains_synthetic_human=true` in AdFlight pre-flight compliance |

---

## 3. AI Video Optimization Pipeline (Raw Client Footage → Amazon-Ready Clips)

Once raw footage lands in AdFlight's **Asset Library**, our AI Video Optimizer transforms it into 1–5 compliant Sponsored Products feature videos before calling Amazon's API:

1. **Multimodal Vision Segmentation (Gemini Vision / Frame Scanner)**
   - Scans raw client footage frame-by-frame to locate distinct product demonstrations (e.g., *Watertight Seal Test*, *One-Hand Slip-On Fit*, *Reusable Tear-Resistant Cuff*).
   - Verifies **product frame coverage ≥ 50%** on every candidate segment and rejects blurry frames, 360° turntable spins, or static slideshows.
2. **Automated Single-Feature Slicing (1 Feature = 1 Video)**
   - Cuts **3 to 5 independent 6–15s clips** per ASIN so Amazon can dynamically serve the best feature video for each shopper search query.
   - Enforces a **0–3s visual proof hook** (no slow logo intros).
3. **Compliance Transcoding & Formatting**
   - Encodes to **1920 × 1080 (16:9), H.264 `.mp4`, ≤ 500 MB** (plus optional 9:16 vertical cut).
   - **Strips audio tracks (`-an`)** cleanly for Sponsored Products Video so silent-first pacing is validated before submission.
   - Crops edge-to-edge to guarantee **zero letterboxing / pillarboxing**.
4. **Canonical Amazon File Naming**
   - Automatically names every output file using Amazon's recommended convention:
     ```text
     ASIN_<ASIN>_<Feature_Slug>.mp4
     Example: ASIN_B0F948YG9Y_Watertight_Seal_Test.mp4
     ```
5. **Pre-Moderation Gate**
   - Runs `POST /api/v1/studio/compliance-check` to catch prohibited copy/overlays, confirm ≥50% product coverage, and log synthetic human disclosures before API upload.

---

## 4. Programmatic Upload Flow via Amazon Ads API

Uploading optimized videos into Amazon Sponsored Products uses the **Creative Asset Library API** followed by the **Unified Amazon Ads v1 API** (or Bulksheets).

### Required Headers (All Requests)
```http
Authorization: Bearer <LWA_ACCESS_TOKEN>
Amazon-Advertising-API-ClientId: <LWA_CLIENT_ID>
Amazon-Advertising-API-Scope: <ADVERTISER_PROFILE_ID>
```

### Step 1 — Request Pre-Signed Upload URL
```http
POST /assets/upload
Content-Type: application/json

{
  "fileName": "ASIN_B0F948YG9Y_Watertight_Seal_Test.mp4"
}
```
Returns an ephemeral S3 `url` (valid for **15 minutes**).

### Step 2 — Upload Binary Video File
```http
PUT <presigned_url_from_step_1>
Content-Type: video/mp4

<raw binary MP4 bytes>
```

### Step 3 — Register Video in Creative Asset Library
```http
POST /assets/register
Content-Type: application/json

{
  "name": "ASIN B0F948YG9Y, Watertight Seal Test",
  "url": "<presigned_url_from_step_1>",
  "assetType": "VIDEO",
  "assetSubTypeList": ["PRODUCT_VIDEO"],
  "associatedSubEntityList": [
    {
      "brandEntityId": "ENTITYXXXXXXXXXX"
    }
  ],
  "asinList": ["B0F948YG9Y"]
}
```
> **Note:** Sellers must pass `associatedSubEntityList` containing their `brandEntityId` (fetched once via `GET /brands`).

### Step 4 — Poll Asset Processing Until `ACTIVE`
Video transcoding and initial checks can take **5–30 minutes**. Poll:
```http
GET /assets?assetId=<assetId>
```
Wait until `status == "ACTIVE"`, then record the composite reference `<assetId>:<assetVersion>`.

### Step 5 — Attach Video(s) to Sponsored Products Ad (`v1`)
Attach up to **5 feature videos** to a Sponsored Products ad using the unified `v1` Ads API:
```http
POST /adsApi/v1/create/ads
Content-Type: application/json

{
  "ads": [
    {
      "adGroupId": "YOUR_SP_AD_GROUP_ID",
      "adProduct": "SPONSORED_PRODUCTS",
      "adType": "PRODUCT_AD",
      "state": "ENABLED",
      "creative": {
        "productCreative": {
          "productCreativeSettings": {
            "advertisedProduct": {
              "productId": "B0F948YG9Y",
              "productIdType": "ASIN"
            }
          }
        },
        "spotlightVideos": [
          {
            "assetId": "amzn1.assetlibrary.asset1.xxxx",
            "assetVersion": "version_v1",
            "headline": "Watertight Silicone Seal Test"
          }
        ]
      }
    }
  ]
}
```
> **Bulksheets Alternative:** For high-volume catalogs (100+ ASINs), export the registered `assetId:assetVersion` references directly into Amazon Ads Bulksheets (`Video Asset ID`, `Video Headline`, `Video Description` columns).

---

## 5. How AdFlight Automates This End-to-End

1. **Discover (`Ads Library`)**: Search any keyword → inspect live running Amazon videos & run frame-by-frame Video AI benchmarks.
2. **Talk & Re-Engineer (`Ad Analysis Modal`)**: Chat directly with any competitor ad while referencing your uploaded **Asset Library**, then click **Re-Engineer Creative**.
3. **Upload & Split-Test (`Split Tests`)**: Audit **Sponsored Brands v4** campaign structures, push new creatives straight into a live SB v4 ad group, and discuss Variant A vs. Variant B results directly inside the test.
