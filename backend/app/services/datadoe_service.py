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

from datetime import datetime, timedelta, timezone
import random
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import httpx

from app.config import get_settings
from app.models import CreativeVariant, SplitTest
from app.services.amazon_compliance import build_sp_video_filename, evaluate_creative_compliance

REGIONAL_LWA_ENDPOINTS: dict[str, dict[str, str]] = {
    "NA": {
        "auth_url": "https://www.amazon.com/ap/oa",
        "token_url": "https://api.amazon.com/auth/o2/token",
        "api_host": "https://advertising-api.amazon.com",
    },
    "EU": {
        "auth_url": "https://eu.account.amazon.com/ap/oa",
        "token_url": "https://api.amazon.co.uk/auth/o2/token",
        "api_host": "https://advertising-api-eu.amazon.com",
    },
    "FE": {
        "auth_url": "https://apac.account.amazon.com/ap/oa",
        "token_url": "https://api.amazon.co.jp/auth/o2/token",
        "api_host": "https://advertising-api-fe.amazon.com",
    },
}


def build_one_click_connect_session(
    brand_name: str,
    region: str = "NA",
    marketplace: str = "US",
    provider_override: str | None = None,
) -> dict[str, Any]:
    """Generate a 1-button Amazon Ads client onboarding link.

    - `datadoe` (default): Uses DataDoe's branded approval token flow so sellers click
      one button, approve on the branded page, and sync Amazon Ads bidirectionally with
      zero SP-API involvement (matching the Rivit Rocket production workflow).
    - `direct`: Uses your agency's Login with Amazon (LwA) OAuth 2.0 consent URL for
      direct Amazon Ads API access at 1,000+ seller scale.
    """
    settings = get_settings()
    provider = provider_override or settings.amazon_ads_provider
    state = f"af_st_{uuid4().hex[:16]}"
    approval_token = f"dd_apv_{uuid4().hex[:14]}" if provider == "datadoe" else f"lwa_code_{uuid4().hex[:14]}"
    scopes = ["advertising::campaign_management"]

    if provider == "direct":
        endpoints = REGIONAL_LWA_ENDPOINTS.get(region, REGIONAL_LWA_ENDPOINTS["NA"])
        client_id = settings.amazon_lwa_client_id or "amzn1.application-oa2-client.demo_adflight"
        query = urlencode(
            {
                "client_id": client_id,
                "scope": " ".join(scopes),
                "response_type": "code",
                "redirect_uri": settings.amazon_lwa_redirect_uri,
                "state": state,
            }
        )
        authorization_url = f"{endpoints['auth_url']}?{query}"
        instructions = (
            f"Direct Amazon Ads LwA OAuth ({region}): seller logs in once, approves "
            "advertising::campaign_management, and AdFlight exchanges the 5-minute code "
            "for a 365-day refresh token + profileId."
        )
    else:
        query = urlencode(
            {
                "brand": settings.datadoe_brand_id,
                "client_name": brand_name,
                "region": region,
                "marketplace": marketplace,
                "approval_token": approval_token,
                "scope": "advertising::campaign_management",
                "state": state,
            }
        )
        authorization_url = f"{settings.datadoe_connect_url.rstrip('/')}?{query}"
        instructions = (
            f"DataDoe Branded 1-Click Connect ({region}/{marketplace}): seller approves "
            "Amazon Ads access via your branded approval token (no SP-API required)."
        )

    return {
        "provider": provider,
        "region": region,
        "marketplace": marketplace,
        "state": state,
        "approval_token": approval_token,
        "authorization_url": authorization_url,
        "scopes": scopes,
        "instructions": instructions,
    }


def default_connection_expiry() -> datetime:
    """Amazon Ads OAuth / branded refresh tokens expire 365 days after consent."""
    return datetime.now(timezone.utc) + timedelta(days=365)

DELEGATED_AMAZON_SCOPES = [
    "advertising::creative_assets:write (Stage 1 Asset Library via DataDoe)",
    "advertising::sponsored_brands:v4 (SB Product Collection & Brand Video via DataDoe)",
    "advertising::sponsored_display:creatives (SD Image & Video via DataDoe)",
    "advertising::sponsored_products:video (SP Multi-Video 1-5/ASIN via DataDoe)",
    "advertising::campaign_reporting:read (Split-Test Telemetry & SP-API Profit via DataDoe)",
]


def build_datadoe_creative_payload(
    creative: CreativeVariant,
    campaign_id: str,
    ad_group_id: str | None,
    marketplace: str,
) -> dict[str, Any]:
    """Canonical two-stage Amazon Ads v4 payload sent to DataDoe.

    Stage 1 registers raw media in Amazon's Creative Asset Library to obtain a
    versioned `amzn1.assetlibrary.asset1.*` token.
    Stage 2 attaches that token to the format-specific Amazon Ads endpoint
    (`/sb/v4/ads`, `/sb/v4/ads/brandVideo`, `/sd/creatives`, or `sp/video`).
    """
    settings = get_settings()
    token_stub = f"amzn1.assetlibrary.asset1.{creative.id.replace('-', '')[:18]}:version_v1"
    compliance = evaluate_creative_compliance(
        ad_type=creative.ad_type,
        headline=creative.headline,
        body_copy=creative.body_copy,
        marketplace=marketplace,
        feature_focus=creative.headline if creative.ad_type == "Sponsored Products Video" else None,
    )

    if creative.ad_type == "Sponsored Display":
        stage2 = {
            "amazonEndpoint": "POST /sd/creatives",
            "body": {
                "adGroupId": ad_group_id or "dd_adg_sd_default",
                "creativeType": "IMAGE",
                "properties": {
                    "headline": creative.headline[:50],
                    "customImage": {"assetId": token_stub},
                },
            },
        }
    elif creative.ad_type == "Sponsored Brands Video":
        stage2 = {
            "amazonEndpoint": "POST /sb/v4/ads/brandVideo",
            "headers": {"Content-Type": "application/vnd.sbadresource.v4+json"},
            "body": {
                "ads": [
                    {
                        "name": f"{creative.brand_name} — {creative.variant_label}",
                        "state": "ENABLED",
                        "adGroupId": ad_group_id or "dd_adg_sbv_default",
                        "creative": {
                            "brandName": creative.brand_name,
                            "headline": creative.headline[:50],
                            "videoAssetIds": [token_stub],
                        },
                    }
                ]
            },
        }
    elif creative.ad_type == "Sponsored Products Video":
        stage2 = {
            "amazonEndpoint": "POST /sp/video",
            "body": {
                "adGroupId": ad_group_id or "dd_adg_sp_video",
                "videoFeatureSlots": [
                    {
                        "featureFocus": creative.headline,
                        "canonicalFilename": build_sp_video_filename("B0EVR1PACK", creative.headline),
                        "videoAssetId": token_stub,
                        "audioStrippedSilentFirst": True,
                        "minProductFrameCoveragePct": 50,
                    }
                ],
            },
        }
    else:
        stage2 = {
            "amazonEndpoint": "POST /sb/v4/ads",
            "headers": {"Content-Type": "application/vnd.sbadresource.v4+json"},
            "body": {
                "ads": [
                    {
                        "name": f"{creative.brand_name} — {creative.variant_label}",
                        "state": "ENABLED",
                        "adGroupId": ad_group_id or "dd_adg_brand_hero",
                        "creative": {
                            "brandName": creative.brand_name,
                            "headline": creative.headline[:50],
                            "customImages": [
                                {
                                    "assetId": token_stub,
                                    "crop": {"top": 0, "left": 0, "width": 1200, "height": 628},
                                }
                            ],
                        },
                    }
                ]
            },
        }

    return {
        "accountId": settings.datadoe_account_id or "dd_acct_everleaf_demo",
        "marketplace": marketplace,
        "campaignId": campaign_id,
        "adGroupId": ad_group_id,
        "adFormat": creative.ad_type,
        "stage1_assetLibraryRegistration": {
            "amazonEndpoints": ["POST /assets/upload", "POST /assets/register"],
            "datadoeAction": "AMAZON_ADS_ASSETS_ADD",
            "sourceAssetUrl": creative.image_url,
            "expectedAssetToken": token_stub,
        },
        "stage2_amazonAdsMutation": stage2,
        "preModerationCheck": {
            "passed": compliance["passed"],
            "readinessScore": compliance["readiness_score"],
            "errors": compliance["errors"],
        },
        "metadata": {
            "source": "adflight-open-api",
            "creativeId": creative.id,
            "aiProvider": creative.provider,
            "aiModel": creative.model_name,
            "approvalStatus": creative.approval_status,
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
    job_id = f"amzn_job_{uuid4().hex[:10]}"
    amazon_creative_id = f"amzn_sb_cr_{uuid4().hex[:8]}"
    response_payload = {
        "jobId": job_id,
        "amazonCreativeId": amazon_creative_id,
        "status": "accepted_for_moderation",
        "channel": "Amazon Ads Sandbox",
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
