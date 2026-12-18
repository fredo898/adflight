"""Keyword-to-Creative Sponsored Ads Performance & Mismatch Detection routes."""

from __future__ import annotations

from collections import defaultdict
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import KeywordCreativePerformance
from app.schemas import KeywordMismatchOpportunity, KeywordPerformanceOut

router = APIRouter(prefix="/api/v1/performance", tags=["Sponsored Ads Keyword Performance"])


def compute_keyword_mismatches(rows: list[KeywordCreativePerformance]) -> list[KeywordMismatchOpportunity]:
    """Identify keyword clusters underperforming due to a creative-to-intent mismatch.

    Example: A water bottle running a Travel creative performs well on Travel keywords
    (0.85% CTR), but drops sharply on School keywords (0.40% CTR) — flagging an
    immediate opportunity to swap in a School-tailored creative for that campaign.
    """
    by_product: dict[str, list[KeywordCreativePerformance]] = defaultdict(list)
    for r in rows:
        by_product[r.product_name].append(r)

    opportunities: list[KeywordMismatchOpportunity] = []
    for product_name, prod_rows in by_product.items():
        # Group by keyword_cluster
        by_cluster: dict[str, list[KeywordCreativePerformance]] = defaultdict(list)
        for r in prod_rows:
            by_cluster[r.keyword_cluster].append(r)

        cluster_stats: list[dict] = []
        for cluster_name, c_rows in by_cluster.items():
            total_imp = sum(x.impressions for x in c_rows)
            total_clicks = sum(x.clicks for x in c_rows)
            total_conv = sum(x.conversions for x in c_rows)
            total_spend = sum(x.spend for x in c_rows)
            total_sales = sum(x.sales for x in c_rows)
            ctr = round((total_clicks / total_imp) * 100, 2) if total_imp else 0.0
            cvr = round((total_conv / total_clicks) * 100, 2) if total_clicks else 0.0
            roas = round(total_sales / total_spend, 2) if total_spend else 0.0
            cluster_stats.append(
                {
                    "cluster": cluster_name,
                    "rows": c_rows,
                    "ctr": ctr,
                    "cvr": cvr,
                    "roas": roas,
                }
            )

        if len(cluster_stats) < 2:
            continue

        best = max(cluster_stats, key=lambda c: c["ctr"])
        for stat in cluster_stats:
            if stat["cluster"] == best["cluster"]:
                continue
            gap_pct = round(((best["ctr"] - stat["ctr"]) / max(best["ctr"], 0.01)) * 100, 1)
            if gap_pct >= 20.0:
                sample = stat["rows"][0]
                kws = [r.keyword for r in stat["rows"]]
                opportunities.append(
                    KeywordMismatchOpportunity(
                        product_name=product_name,
                        asin=sample.asin,
                        campaign_id=sample.campaign_id,
                        campaign_name=sample.campaign_name,
                        keyword_cluster=stat["cluster"],
                        keywords=kws,
                        active_creative_theme=sample.active_creative_theme,
                        cluster_ctr=stat["ctr"],
                        benchmark_cluster=best["cluster"],
                        benchmark_ctr=best["ctr"],
                        ctr_gap_pct=gap_pct,
                        cluster_cvr=stat["cvr"],
                        cluster_roas=stat["roas"],
                        recommended_action=(
                            f"Campaign '{sample.campaign_name}' is showing '{sample.active_creative_theme}' creative "
                            f"on {stat['cluster']} keywords ({stat['ctr']}% CTR vs {best['ctr']}% on {best['cluster']} — "
                            f"{gap_pct}% lower). Swap in a dedicated {stat['cluster']}-focused creative."
                        ),
                        suggested_creative_brief=(
                            f"Create a clean, text-free Sponsored Brand lifestyle creative for {product_name} "
                            f"tailored specifically to {stat['cluster']} shoppers searching {', '.join(kws[:2])}. "
                            f"Highlight practical {stat['cluster'].lower()} use cases with <=50-char benefit headline."
                        ),
                    )
                )
    return opportunities


@router.get(
    "/keywords",
    response_model=list[KeywordPerformanceOut],
    summary="List Sponsored Ads performance by keyword cluster and active creative",
)
def list_keyword_performance(
    product_name: str | None = Query(default=None),
    cluster: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[KeywordCreativePerformance]:
    query = db.query(KeywordCreativePerformance)
    if product_name:
        query = query.filter(KeywordCreativePerformance.product_name.ilike(f"%{product_name}%"))
    if cluster:
        query = query.filter(KeywordCreativePerformance.keyword_cluster.ilike(f"%{cluster}%"))
    return query.order_by(KeywordCreativePerformance.product_name, KeywordCreativePerformance.ctr.desc()).all()


@router.get(
    "/mismatches",
    response_model=list[KeywordMismatchOpportunity],
    summary="Detect keyword clusters underperforming due to creative-intent mismatch",
)
def get_keyword_mismatches(db: Session = Depends(get_db)) -> list[KeywordMismatchOpportunity]:
    rows = db.query(KeywordCreativePerformance).all()
    return compute_keyword_mismatches(rows)
