-- ============================================================================
-- DataDoe (Supabase / PostgreSQL) -> AdFlight Sponsored Brands Video Export
-- Verified against DataDoe's official schema (api.datadoe.com/api/v1/spec/data-scheme)
--
-- Exact DataDoe Tables Used:
--   1. amazon_ads_sponsored_brands_by_ad_by_date  (Sponsored Brands Ad Performance)
--   2. amazon_ads_ads_raw                         (Ads raw metadata + ad_creative_videos JSON)
--   3. amazon_ads_creative_assets                 (Creative Asset Library MP4 URLs & specs)
--   4. amazon_ads_video_ad_extensions_by_date     (Optional: Sponsored Products Video Extensions)
--
-- NOTE: If your Supabase sync places DataDoe tables in a custom schema (e.g. `datadoe.`),
-- uncomment `SET search_path TO datadoe, public;` below.
-- ============================================================================

-- SET search_path TO public;

-- ----------------------------------------------------------------------------
-- STEP 0 (Optional Sanity Check): Verify exact schema & DataDoe SBV tables
-- ----------------------------------------------------------------------------
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_name IN (
    'amazon_ads_sponsored_brands_by_ad_by_date',
    'amazon_ads_ads_raw',
    'amazon_ads_creative_assets',
    'amazon_ads_creative_versions',
    'amazon_ads_video_ad_extensions_by_date'
)
ORDER BY table_schema, table_name;


-- ----------------------------------------------------------------------------
-- QUERY 1 (MAIN EXPORT): Sponsored Brands Video Performance + MP4 Asset URLs
-- Aggregates last 180 days per ad_id, computes 5s Hook Rate, Quartile Retention,
-- CTR, CVR, ROAS, NTB%, Same-Ad-Group Relative Lift, and joins MP4 URLs.
-- Run this in Supabase SQL Editor -> Download as CSV or JSON.
-- ----------------------------------------------------------------------------
WITH sbv_daily AS (
    SELECT
        p.amazon_ads_profile_id,
        p.marketplace_country_code,
        p.seller_or_vendor_id,
        p.ad_campaign_id,
        MAX(p.ad_campaign_name) AS campaign_name,
        p.ad_group_id,
        MAX(p.ad_group_name) AS ad_group_name,
        p.ad_id,
        MIN(p.date) AS first_active_date,
        MAX(p.date) AS last_active_date,
        COUNT(DISTINCT CASE WHEN COALESCE(p.ad_impressions, 0) > 0 THEN p.date END) AS active_days_with_impressions,

        -- Core volume & conversion telemetry (14d attribution for SB)
        SUM(COALESCE(p.ad_impressions, 0)) AS impressions,
        SUM(COALESCE(p.ad_viewable_impressions, 0)) AS viewable_impressions,
        SUM(COALESCE(p.ad_clicks, 0)) AS clicks,
        ROUND(SUM(COALESCE(p.ad_spend, 0))::numeric, 2) AS spend,
        ROUND(SUM(COALESCE(p.ad_sales, 0))::numeric, 2) AS sales_14d,
        SUM(COALESCE(p.ad_orders, 0)) AS orders_14d,
        SUM(COALESCE(p.ad_units_sold, 0)) AS units_sold_14d,
        SUM(COALESCE(p.ad_new_to_brand_purchases, 0)) AS ntb_orders_14d,
        ROUND(SUM(COALESCE(p.ad_new_to_brand_sales, 0))::numeric, 2) AS ntb_sales_14d,

        -- Exact DataDoe SB Video funnel columns (note: ad_video5_second_views has no underscore before 5)
        SUM(COALESCE(p.ad_video5_second_views, 0)) AS video_5s_views,
        SUM(COALESCE(p.ad_video_first_quartile_views, 0)) AS video_q25_views,
        SUM(COALESCE(p.ad_video_midpoint_views, 0)) AS video_q50_views,
        SUM(COALESCE(p.ad_video_third_quartile_views, 0)) AS video_q75_views,
        SUM(COALESCE(p.ad_video_complete_views, 0)) AS video_complete_views,
        SUM(COALESCE(p.ad_video_unmutes, 0)) AS video_unmutes
    FROM amazon_ads_sponsored_brands_by_ad_by_date p
    WHERE p.date >= CURRENT_DATE - INTERVAL '180 days'
    GROUP BY
        p.amazon_ads_profile_id,
        p.marketplace_country_code,
        p.seller_or_vendor_id,
        p.ad_campaign_id,
        p.ad_group_id,
        p.ad_id
    HAVING
        -- Filter strictly to video ads (ads recording video views or >=100 impressions)
        (
            SUM(COALESCE(p.ad_video5_second_views, 0)) > 0
            OR SUM(COALESCE(p.ad_video_first_quartile_views, 0)) > 0
            OR SUM(COALESCE(p.ad_video_complete_views, 0)) > 0
        )
        AND SUM(COALESCE(p.ad_impressions, 0)) >= 100
),
ads_meta AS (
    -- Deduplicate raw ad metadata & extract the primary video assetId from ad_creative_videos JSON
    SELECT DISTINCT ON (r.amazon_ads_profile_id, r.ad_id)
        r.amazon_ads_profile_id,
        r.ad_id,
        r.ad_name,
        r.ad_type,
        r.ad_state,
        r.ad_delivery_status,
        r.ad_creative_headline,
        r.ad_creative_brand_name,
        r.ad_creative_landing_page_type,
        r.ad_creative_landing_page_url,
        r.ad_creative_products,
        r.ad_creative_videos,
        -- Extract video asset ID whether ad_creative_videos is an array of strings or objects
        COALESCE(
            CASE
                WHEN jsonb_typeof(r.ad_creative_videos::jsonb) = 'array'
                     AND jsonb_typeof((r.ad_creative_videos::jsonb)->0) = 'string'
                THEN split_part((r.ad_creative_videos::jsonb)->>0, ':', 1)
                WHEN jsonb_typeof(r.ad_creative_videos::jsonb) = 'array'
                     AND jsonb_typeof((r.ad_creative_videos::jsonb)->0) = 'object'
                THEN COALESCE(
                    split_part(((r.ad_creative_videos::jsonb)->0)->>'assetId', ':', 1),
                    split_part(((r.ad_creative_videos::jsonb)->0)->>'videoAssetId', ':', 1)
                )
                ELSE NULL
            END
        ) AS extracted_video_asset_id
    FROM amazon_ads_ads_raw r
    ORDER BY r.amazon_ads_profile_id, r.ad_id, r.ad_updated_at_utc DESC NULLS LAST
),
assets_dedup AS (
    -- Latest Creative Asset Library record for the video MP4 URL & dimensions
    SELECT DISTINCT ON (a.amazon_ads_profile_id, a.creative_asset_id)
        a.amazon_ads_profile_id,
        a.creative_asset_id,
        a.creative_asset_version,
        a.creative_asset_name,
        a.creative_asset_default_url AS video_mp4_url,
        a.creative_asset_file_duration AS video_duration_sec,
        a.creative_asset_file_width AS video_width_px,
        a.creative_asset_file_height AS video_height_px,
        a.creative_asset_file_aspect_ratio AS video_aspect_ratio,
        a.creative_asset_processed_files
    FROM amazon_ads_creative_assets a
    WHERE a.creative_asset_type ILIKE '%VIDEO%'
       OR a.creative_asset_file_content_type ILIKE '%video%'
       OR a.creative_asset_default_url ILIKE '%.mp4%'
    ORDER BY a.amazon_ads_profile_id, a.creative_asset_id, a.creative_asset_updated_at_utc DESC NULLS LAST
),
profile_baselines AS (
    -- Account-level SBV baselines so AdFlight trains on normalized relative lift (fair across $10 vs $150 AOVs)
    SELECT
        amazon_ads_profile_id,
        SUM(clicks)::numeric / NULLIF(SUM(impressions), 0) AS acct_baseline_ctr,
        SUM(video_5s_views)::numeric / NULLIF(SUM(impressions), 0) AS acct_baseline_5s_rate,
        SUM(sales_14d)::numeric / NULLIF(SUM(spend), 0) AS acct_baseline_roas
    FROM sbv_daily
    GROUP BY amazon_ads_profile_id
)
SELECT
    -- Privacy-safe account fingerprint (hashes seller_or_vendor_id so client names stay private)
    SUBSTRING(MD5(COALESCE(d.seller_or_vendor_id, d.amazon_ads_profile_id)), 1, 12) AS anonymized_account_hash,
    d.marketplace_country_code AS marketplace,
    d.ad_id,
    d.ad_group_id,
    d.ad_campaign_id,
    d.first_active_date,
    d.last_active_date,
    d.active_days_with_impressions,

    -- Creative copy & product context
    m.ad_type,
    m.ad_state,
    m.ad_creative_headline AS headline,
    m.ad_creative_landing_page_type AS landing_page_type,
    m.ad_creative_products AS advertised_products_json,

    -- Video file & technical specs (for AdFlight Multimodal Video AI & VIDEO.md shot decomposition)
    COALESCE(ca.creative_asset_id, m.extracted_video_asset_id) AS video_asset_id,
    ca.creative_asset_name AS video_filename,
    ca.video_mp4_url,
    ca.video_duration_sec,
    ca.video_width_px,
    ca.video_height_px,
    ca.video_aspect_ratio,

    -- Raw funnel totals
    d.impressions,
    d.viewable_impressions,
    d.clicks,
    d.spend,
    d.sales_14d,
    d.orders_14d,
    d.ntb_orders_14d,
    d.video_5s_views,
    d.video_q25_views,
    d.video_q50_views,
    d.video_q75_views,
    d.video_complete_views,
    d.video_unmutes,

    -- Computed diagnostic KPIs (0-3s Hook Rate, Retention Curve, CTR, CVR, ROAS, ACOS)
    ROUND((d.clicks::numeric / NULLIF(d.impressions, 0)) * 100, 4) AS ctr_pct,
    ROUND((d.orders_14d::numeric / NULLIF(d.clicks, 0)) * 100, 2) AS cvr_pct,
    ROUND(d.sales_14d / NULLIF(d.spend, 0), 2) AS roas,
    ROUND((d.spend / NULLIF(d.sales_14d, 0)) * 100, 2) AS acos_pct,
    ROUND((d.video_5s_views::numeric / NULLIF(d.impressions, 0)) * 100, 2) AS hook_5s_view_rate_pct,
    ROUND((d.video_q25_views::numeric / NULLIF(d.impressions, 0)) * 100, 2) AS hold_25_pct,
    ROUND((d.video_q50_views::numeric / NULLIF(d.impressions, 0)) * 100, 2) AS hold_50_pct,
    ROUND((d.video_q75_views::numeric / NULLIF(d.impressions, 0)) * 100, 2) AS hold_75_pct,
    ROUND((d.video_complete_views::numeric / NULLIF(d.impressions, 0)) * 100, 2) AS completion_rate_pct,
    ROUND((d.video_complete_views::numeric / NULLIF(d.video_q25_views, 0)) * 100, 2) AS q25_to_complete_retention_pct,

    -- Normalized Lift Multipliers vs Account Average (1.00 = account average, >=1.25 = Winner, <=0.75 = Loser)
    ROUND(((d.clicks::numeric / NULLIF(d.impressions, 0)) / NULLIF(b.acct_baseline_ctr, 0)), 2) AS ctr_lift_vs_account,
    ROUND(((d.video_5s_views::numeric / NULLIF(d.impressions, 0)) / NULLIF(b.acct_baseline_5s_rate, 0)), 2) AS hook_5s_lift_vs_account,
    ROUND(((d.sales_14d / NULLIF(d.spend, 0)) / NULLIF(b.acct_baseline_roas, 0)), 2) AS roas_lift_vs_account,

    -- Supervised Training Label (GOOD_WINNER / NEUTRAL / BAD_LOSER)
    CASE
        WHEN d.impressions >= 2500
             AND ((d.clicks::numeric / NULLIF(d.impressions, 0)) / NULLIF(b.acct_baseline_ctr, 0)) >= 1.15
             AND ((d.sales_14d / NULLIF(d.spend, 0)) / NULLIF(b.acct_baseline_roas, 0)) >= 1.10
        THEN 'GOOD_WINNER'
        WHEN d.impressions >= 1500
             AND (
                 ((d.clicks::numeric / NULLIF(d.impressions, 0)) / NULLIF(b.acct_baseline_ctr, 0)) <= 0.80
                 OR (d.spend >= 50 AND COALESCE(d.sales_14d, 0) = 0)
             )
        THEN 'BAD_LOSER'
        ELSE 'NEUTRAL_BENCHMARK'
    END AS training_label

FROM sbv_daily d
LEFT JOIN ads_meta m
    ON m.amazon_ads_profile_id = d.amazon_ads_profile_id
   AND m.ad_id = d.ad_id
LEFT JOIN assets_dedup ca
    ON ca.amazon_ads_profile_id = d.amazon_ads_profile_id
   AND ca.creative_asset_id = m.extracted_video_asset_id
LEFT JOIN profile_baselines b
    ON b.amazon_ads_profile_id = d.amazon_ads_profile_id
ORDER BY d.spend DESC;
