# DataDoe Integration Guide

AdFlight intentionally delegates **Amazon Ads API authentication, LWA token refresh, profile selection, and rate-limit management** to **DataDoe**.

This keeps Amazon seller/advertising credentials completely isolated from the creative collaboration layer. AdFlight only requires narrow access via DataDoe for two workflows:

1. **Pushing Approved Creative Packages** (`POST {DATADOE_API_URL}/creatives/upload`)
2. **Pulling Split-Test Campaign Telemetry** (`GET {DATADOE_API_URL}/campaigns/{campaign_id}/metrics`)

## Delegated Amazon Ads Scopes

When configuring your DataDoe connection, only the following narrow scopes are needed:

- `advertising::creative_assets:write` — Upload generated Sponsored Brand / Sponsored Display creatives
- `advertising::sponsored_brands:creative_sync` — Attach approved creative assets to target campaigns/ad groups
- `advertising::campaign_reporting:read` — Read Variant A / Variant B impressions, CTR, CVR, and ROAS

## Outbound Creative Upload Payload

Every call to `POST /api/v1/datadoe/publish` builds this canonical payload in `backend/app/services/datadoe_service.py`:

```json
{
  "accountId": "dd_acct_everleaf_demo",
  "marketplace": "US",
  "campaignId": "dd_cmp_everleaf_sb_01",
  "adGroupId": "dd_adg_brand_hero",
  "adFormat": "Sponsored Brand",
  "creative": {
    "externalId": "creative-var-b",
    "brandName": "Everleaf Outdoor Gear",
    "headline": "Built for the Wild. Made for You.",
    "bodyCopy": "Durable. Sustainable. Dependable.",
    "ctaText": "Explore Outdoor",
    "assetUrl": "/demo/everleaf-hiker.jpg",
    "approvalStatus": "approved"
  },
  "metadata": {
    "source": "adflight-open-api",
    "aiProvider": "mock",
    "aiModel": "adflight-mock-studio-v1"
  }
}
```

## Approval Guardrail

Pass `"require_approval": true` in `POST /api/v1/datadoe/publish` to guarantee that only creatives formally signed off by a brand stakeholder in the **Creative Review Room** can be transmitted to DataDoe and Amazon Ads.
