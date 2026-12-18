"""DataDoe Amazon Ads API Connector.

Because Amazon Ads API OAuth, profile management, and rate-limiting are delegated
to DataDoe, AdFlight only communicates with DataDoe's narrow creative-upload and
split-test telemetry endpoints:

  1. POST {DATADOE_API_URL}/creatives/upload   -> Push approved creative package to Amazon
  2. GET  {DATADOE_API_URL}/campaigns/{id}/metrics -> Pull A/B creative performance (CTR/CVR/ROAS)

Set `DATADOE_MODE=live`, `DATADOE_API_KEY`, and `DATADOE_ACCOUNT_ID` in `.env`
to send live requests; defaults to `mock` sandbox mode for open-source demos.
"""

from __future__ import annotations

from datetime import datetime, timezone
import random
from typing import Any
from uuid import uuid4

import httpx

from app.config import get_settings
from app.models import CreativeVariant, SplitTest

DELEGATED_AMAZON_SCOPES = [
    "advertising::creative_assets:write (via DataDoe)",
    "advertising::campaign_reporting:read (via DataDoe)",
    "advertising::sponsored_brands:creative_sync (via DataDoe)",
]


def build_datadoe_creative_payload(
    creative: CreativeVariant,
    campaign_id: str,
    ad_group_id: str | None,
    marketplace: str,
) -> dict[str, Any]:
    """Canonical payload contract sent to DataDoe for Amazon Ads creative upload."""
    settings = get_settings()
    return {
        "accountId": settings.datadoe_account_id or "dd_acct_everleaf_demo",
        "marketplace": marketplace,
        "campaignId": campaign_id,
        "adGroupId": ad_group_id,
        "adFormat": creative.ad_type,
        "creative": {
            "externalId": creative.id,
            "brandName": creative.brand_name,
            "headline": creative.headline,
            "bodyCopy": creative.body_copy,
            "ctaText": creative.cta_text,
            "assetUrl": creative.image_url,
            "approvalStatus": creative.approval_status,
        },
        "metadata": {
            "source": "adflight-open-api",
            "aiProvider": creative.provider,
            "aiModel": creative.model_name,
        },
    }


async def push_creative_via_datadoe(
    creative: CreativeVariant,
    campaign_id: str,
    ad_group_id: str | None = None,
    marketplace: str = "US",
) -> tuple[bool, str, str, dict[str, Any], dict[str, Any]]:
    """Push an approved creative to Amazon Ads through DataDoe.

    Returns: (is_mock, job_id, status, request_payload, response_payload)
    """
    settings = get_settings()
    request_payload = build_datadoe_creative_payload(creative, campaign_id, ad_group_id, marketplace)

    if settings.datadoe_mode == "live" and settings.datadoe_api_key:
        url = f"{settings.datadoe_api_url.rstrip('/')}/creatives/upload"
        headers = {
            "Authorization": f"Bearer {settings.datadoe_api_key}",
            "Content-Type": "application/json",
            "X-AdFlight-Client": "adflight/0.1.0",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=headers, json=request_payload)
            resp.raise_for_status()
            data = resp.json()
        job_id = str(data.get("jobId") or data.get("id") or f"dd_job_{uuid4().hex[:10]}")
        status = str(data.get("status") or "accepted")
        return False, job_id, status, request_payload, data

    # Sandbox / Mock response mirroring DataDoe's async creative ingestion response
    job_id = f"dd_job_{uuid4().hex[:10]}"
    amazon_creative_id = f"amzn_sb_cr_{uuid4().hex[:8]}"
    response_payload = {
        "jobId": job_id,
        "amazonCreativeId": amazon_creative_id,
        "status": "accepted_for_moderation",
        "delegatedVia": "DataDoe Sandbox",
        "estimatedModerationMinutes": 15,
        "receivedAt": datetime.now(timezone.utc).isoformat(),
    }
    return True, job_id, "accepted_for_moderation", request_payload, response_payload


async def sync_split_test_metrics_from_datadoe(split_test: SplitTest) -> dict[str, Any]:
    """Pull updated Variant A/B performance telemetry from DataDoe."""
    settings = get_settings()

    if settings.datadoe_mode == "live" and settings.datadoe_api_key:
        url = f"{settings.datadoe_api_url.rstrip('/')}/campaigns/{split_test.datadoe_campaign_id}/metrics"
        headers = {"Authorization": f"Bearer {settings.datadoe_api_key}"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            return resp.json()

    # Deterministic slight refresh in sandbox mode to demonstrate live telemetry syncing
    delta_a_imp = random.randint(400, 1200)
    delta_b_imp = random.randint(450, 1300)
    split_test.a_impressions += delta_a_imp
    split_test.b_impressions += delta_b_imp
    split_test.a_ctr = round(max(0.25, split_test.a_ctr + random.uniform(-0.01, 0.02)), 2)
    split_test.b_ctr = round(max(0.35, split_test.b_ctr + random.uniform(0.0, 0.02)), 2)
    split_test.a_roas = round(max(2.5, split_test.a_roas + random.uniform(-0.05, 0.08)), 2)
    split_test.b_roas = round(max(3.5, split_test.b_roas + random.uniform(0.02, 0.12)), 2)
    split_test.winner = "variant_b" if split_test.b_roas >= split_test.a_roas else "variant_a"
    split_test.confidence_level = min(99, max(92, split_test.confidence_level + random.choice([0, 1])))
    split_test.last_synced_at = datetime.now(timezone.utc)
    return {
        "mode": "mock",
        "campaignId": split_test.datadoe_campaign_id,
        "syncedAt": split_test.last_synced_at.isoformat(),
    }
