"use client";

import React, { useEffect, useState } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  Clapperboard,
  DollarSign,
  ExternalLink,
  Film,
  Loader2,
  MousePointerClick,
  Play,
  Sparkles,
  Star,
  Target,
  TrendingUp,
  VolumeX,
  Wand2,
  X,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { AdAnalysis, ScrapedAd } from "@/lib/types";

interface AdAnalysisModalProps {
  ad: ScrapedAd | null;
  onClose: () => void;
  onGenerateUpgrade: (
    ad: ScrapedAd,
    brief: string,
    targetFormat: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video"
  ) => void;
}

export function AdAnalysisModal({ ad, onClose, onGenerateUpgrade }: AdAnalysisModalProps) {
  const [analysis, setAnalysis] = useState<AdAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ad) {
      setAnalysis(null);
      return;
    }
    setLoading(true);
    setError(null);
    api
      .getAdAnalysis(ad.id)
      .then((data) => setAnalysis(data))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analysis"))
      .finally(() => setLoading(false));
  }, [ad]);

  if (!ad) return null;

  const isVideo = ad.ad_type.toLowerCase().includes("video");

  return (
    <div
      className="fixed inset-0 z-50 bg-[#063B23]/65 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
      onClick={onClose}
    >
      <div
        className="w-full max-w-5xl bg-[#F8F6F0] rounded-2xl border border-[#C6D5CA] shadow-2xl overflow-hidden my-auto max-h-[92vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="bg-[#063B23] text-[#F8F6F0] px-6 py-4 flex items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white">
                {isVideo && <Play className="w-3 h-3 fill-current" />}
                {ad.ad_type}
              </span>
              <span className="text-[11px] font-mono bg-white/10 text-[#CBE0D2] px-2 py-0.5 rounded">
                Keyword: &quot;{ad.search_keyword}&quot;
              </span>
              {ad.asin && (
                <span className="text-[11px] font-mono bg-white/10 text-[#CBE0D2] px-2 py-0.5 rounded">
                  ASIN: {ad.asin}
                </span>
              )}
            </div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide mt-1.5 leading-tight">
              {ad.brand_name} — {isVideo ? "AI Video Breakdown & Reverse-Engineering Blueprint" : "Creative Teardown & Video Reverse-Engineering"}
            </h2>
          </div>
          <button
            onClick={onClose}
            aria-label="Close analysis"
            className="p-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="p-5 sm:p-6 overflow-y-auto overflow-x-hidden space-y-5 flex-1">
          {/* Top Summary: Ad Visual + Spend/CTR/SOV KPIs */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
            <div className="lg:col-span-4 min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-4 flex flex-col justify-between">
              <div>
                <div className="relative rounded-lg overflow-hidden aspect-[4/3] bg-black border border-[#E6ECE6]">
                  {ad.video_url ? (
                    <video
                      src={ad.video_url}
                      poster={resolveMediaUrl(ad.image_url)}
                      controls
                      playsInline
                      preload="metadata"
                      className="w-full h-full object-contain bg-black"
                    />
                  ) : (
                    <>
                      <img
                        src={resolveMediaUrl(ad.image_url)}
                        alt={ad.headline}
                        className="w-full h-full object-cover"
                      />
                      {isVideo && (
                        <div className="absolute inset-0 bg-black/30 flex flex-col items-center justify-center gap-1.5">
                          <div className="w-12 h-12 rounded-full bg-[#0A5C36]/95 border-2 border-white text-white flex items-center justify-center shadow-lg">
                            <Play className="w-5 h-5 fill-white ml-0.5" />
                          </div>
                          <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-black/75 text-white">
                            Running Amazon Video Ad
                          </span>
                        </div>
                      )}
                    </>
                  )}
                </div>
                <h3 className="text-sm font-bold text-[#1C2421] mt-3 leading-snug">
                  {ad.headline}
                </h3>
                <p className="text-xs text-[#54645C] mt-1">{ad.subheadline}</p>
              </div>
              <div className="mt-3 pt-3 border-t border-[#EDF1ED] space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-[#1C2421] font-semibold">
                    {ad.rating && (
                      <span className="inline-flex items-center gap-0.5">
                        <Star className="w-3.5 h-3.5 fill-amber-500 text-amber-500" />
                        {ad.rating}
                        {ad.review_count ? ` (${ad.review_count.toLocaleString()})` : ""}
                      </span>
                    )}
                    {ad.price_display && <span className="text-[#0A5C36] font-bold">{ad.price_display}</span>}
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <a
                    href={
                      ad.landing_url ||
                      (ad.asin && ad.asin.startsWith("B0")
                        ? `https://www.amazon.com/dp/${ad.asin}`
                        : `https://www.amazon.com/s?k=${encodeURIComponent(ad.search_keyword)}`)
                    }
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-1 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white"
                  >
                    Open Ad on Amazon <ExternalLink className="w-3 h-3" />
                  </a>
                  <a
                    href={`https://www.amazon.com/s?k=${encodeURIComponent(ad.search_keyword)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg border border-[#CFD8D0] bg-white hover:border-[#0A5C36] text-[#063B23]"
                  >
                    Live SERP <ExternalLink className="w-3 h-3" />
                  </a>
                  {ad.video_url && (
                    <a
                      href={ad.video_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg border border-[#CFD8D0] bg-[#F4F6F3] hover:border-[#0A5C36] text-[#1C2421]"
                    >
                      Raw MP4 <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              </div>
            </div>

            {/* KPIs & Criteria */}
            <div className="lg:col-span-8 min-w-0 flex flex-col justify-between gap-3">
              {loading ? (
                <div className="flex-1 bg-white rounded-xl border border-[#D8E0D8] p-8 flex items-center justify-center gap-2 text-sm text-[#4F6057]">
                  <Loader2 className="w-4 h-4 animate-spin" /> Running creative, spend &amp; video breakdown...
                </div>
              ) : error || !analysis ? (
                <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-xs text-rose-900">
                  {error || "Unable to analyze this ad."}
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <DollarSign className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Est. Monthly Spend
                      </div>
                      <div className="text-base font-bold text-[#063B23] mt-1.5 break-words">
                        {analysis.estimated_monthly_spend_display}
                      </div>
                      <div className="text-[11px] text-[#5B6B63] mt-0.5 break-words">
                        ~${analysis.estimated_cpc.toFixed(2)} CPC · {analysis.estimated_monthly_clicks.toLocaleString()} clicks/mo
                      </div>
                    </div>

                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <MousePointerClick className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Estimated CTR
                      </div>
                      <div className="flex flex-wrap items-baseline gap-1.5 mt-1.5">
                        <span className="text-xl font-bold text-[#0A5C36]">
                          {analysis.estimated_ctr}%
                        </span>
                        <span
                          className={`text-[11px] font-bold ${
                            analysis.ctr_vs_benchmark_pct >= 0 ? "text-emerald-700" : "text-rose-700"
                          }`}
                        >
                          {analysis.ctr_vs_benchmark_pct >= 0 ? "+" : ""}
                          {analysis.ctr_vs_benchmark_pct}% vs avg
                        </span>
                      </div>
                      <div className="text-[11px] text-[#5B6B63] mt-0.5">
                        Category avg: {analysis.category_benchmark_ctr}%
                      </div>
                    </div>

                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <Target className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Video Hook &amp; SOV
                      </div>
                      <div className="text-xl font-bold text-[#1C2421] mt-1.5">
                        {analysis.video_breakdown.hook_score}/100
                      </div>
                      <div className="text-[11px] text-[#5B6B63] mt-0.5 break-words">
                        ~{analysis.estimated_impression_share_pct}% SOV · {analysis.video_breakdown.product_frame_coverage_pct}% Frame
                      </div>
                    </div>
                  </div>

                  {/* Transparent Estimation Criteria */}
                  <div className="bg-white rounded-xl border border-[#D8E0D8] p-4 min-w-0">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                      <div className="text-xs font-bold uppercase tracking-wider text-[#063B23] flex items-center gap-1.5">
                        <TrendingUp className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        How Spend &amp; CTR Are Calculated (SERP Heuristic Model)
                      </div>
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-100 text-amber-900">
                        Directional Estimate · Public SERP Signals
                      </span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {analysis.spend_criteria.map((c, idx) => (
                        <div
                          key={idx}
                          className="min-w-0 rounded-lg bg-[#F7F8F5] border border-[#E3E9E2] p-2.5"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="text-[11px] font-bold text-[#1C2421]">{c.label}</span>
                            <span className="text-[11px] font-bold text-[#0A5C36] break-words">{c.value}</span>
                          </div>
                          <p className="text-[11px] text-[#55665D] mt-1 leading-snug break-words">{c.detail}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>

          {analysis && (
            <>
              {/* SHOT-BY-SHOT VIDEO BREAKDOWN & REVERSE-ENGINEERING SECTION */}
              <div className="bg-[#1C2421] text-[#F8F6F0] rounded-2xl p-5 border border-[#0A5C36] space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/15 pb-3">
                  <div>
                    <div className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white">
                      <Clapperboard className="w-3 h-3" />
                      {analysis.video_breakdown.is_video_ad
                        ? "Running Video Shot-by-Shot Teardown"
                        : "AI Video Reverse-Engineering Blueprint"}
                    </div>
                    <h3 className="font-[family-name:var(--font-barlow-condensed)] text-xl font-bold uppercase tracking-wide mt-1">
                      How the Video Works &amp; How to Reverse-Engineer Similar Performance
                    </h3>
                  </div>
                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                    <span className="px-2.5 py-1 rounded-lg bg-white/10 font-mono">
                      00:{String(analysis.video_breakdown.duration_seconds).padStart(2, "0")} · {analysis.video_breakdown.aspect_ratio}
                    </span>
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#0A5C36] font-semibold">
                      <VolumeX className="w-3 h-3" /> {analysis.video_breakdown.audio_behavior}
                    </span>
                  </div>
                </div>

                {/* 3-Beat Shot-by-Shot Timeline */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {analysis.video_breakdown.timeline_beats.map((beat, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl bg-white/8 border border-white/15 p-3.5 flex flex-col justify-between gap-2"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-mono font-bold text-[#A8D5BA]">
                            {beat.timestamp}
                          </span>
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                            {beat.product_frame_pct}% Product Frame
                          </span>
                        </div>
                        <div className="text-xs font-bold text-white mt-1.5">{beat.phase}</div>
                        <p className="text-[11px] text-[#D4E3DA] mt-1 leading-relaxed">
                          {beat.visual_action}
                        </p>
                      </div>
                      <div className="pt-2 border-t border-white/10 text-[10px] text-[#A8D5BA] font-medium">
                        {beat.caption_or_audio}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Reverse-Engineered 3-Slot Sponsored Products Multi-Video Replication Plan */}
                <div className="pt-2 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[#A8D5BA]">
                      Reverse-Engineered 1-Feature-Per-Video Replication Plan (Amazon SP Multi-Video · 3 Dynamic SERP Slots)
                    </h4>
                    <span className="text-[10px] text-[#C8DDD0]">
                      Upload 1–5 silent feature clips per ASIN (Amazon auto-serves top 3 per search)
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    {analysis.video_breakdown.sp_multi_video_slots.map((slot) => (
                      <div
                        key={slot.slot_number}
                        className="rounded-xl bg-[#063B23] border border-[#137A4B]/70 p-3.5 flex flex-col justify-between gap-2.5"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-1">
                            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#137A4B] text-white">
                              Video Slot #{slot.slot_number} · {slot.duration_seconds}s
                            </span>
                            <span className="text-[10px] font-bold text-[#A8D5BA]">
                              {slot.product_frame_pct}% Frame
                            </span>
                          </div>
                          <div className="text-xs font-bold text-white mt-1.5">
                            {slot.feature_focus}
                          </div>
                          <p className="text-[11px] text-[#D7E6DC] mt-1 leading-relaxed">
                            <strong>0–3s Hook:</strong> {slot.hook_0_3s}
                          </p>
                        </div>
                        <div className="space-y-1.5">
                          <div className="text-[10px] font-mono bg-black/35 text-[#A8D5BA] px-2 py-1 rounded truncate">
                            {slot.canonical_filename}
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {slot.compliance_checks.map((chk, i) => (
                              <span
                                key={i}
                                className="text-[9px] px-1.5 py-0.5 rounded bg-white/10 text-[#E6F2EA]"
                              >
                                {chk}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Why This Ad Works + How to Beat It */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                <div className="lg:col-span-5 bg-white rounded-xl border border-[#D8E0D8] p-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[#063B23] mb-2.5 flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5 text-[#0A5C36]" />
                    Why This Ad Works
                  </h3>
                  <ul className="space-y-2">
                    {analysis.why_it_works.map((point, idx) => (
                      <li key={idx} className="flex items-start gap-2 text-xs text-[#28352F] leading-relaxed">
                        <CheckCircle2 className="w-4 h-4 text-[#0A5C36] shrink-0 mt-0.5" />
                        <span>{point}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="lg:col-span-7 bg-[#EDF5F0] rounded-xl border border-[#C6DDCE] p-4 space-y-2.5">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[#063B23] flex items-center gap-1.5">
                    <ArrowUpRight className="w-4 h-4 text-[#0A5C36]" />
                    How to Beat It for Your Brand
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    {analysis.improvement_opportunities.map((opp, idx) => (
                      <div key={idx} className="bg-white rounded-xl border border-[#D4E3D9] p-3">
                        <div className="text-xs font-bold text-[#063B23]">{opp.area}</div>
                        <div className="text-[11px] text-rose-800/90 mt-1">
                          <strong>Gap:</strong> {opp.gap}
                        </div>
                        <div className="text-[11px] text-[#2B3932] mt-1 leading-snug">
                          <strong>Play:</strong> {opp.action}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Sticky Action Footer */}
        {analysis && (
          <div className="px-6 py-4 bg-white border-t border-[#DCE3DC] flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs text-[#54645C]">
              Reverse-engineer <strong>{ad.brand_name}</strong> into ready-to-launch assets in AI Studio:
            </span>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => {
                  onGenerateUpgrade(ad, analysis.sp_video_brief, "Sponsored Products Video");
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#1C2421] hover:bg-[#063B23] text-[#F8F6F0] text-xs font-bold cursor-pointer transition-colors"
              >
                <Film className="w-3.5 h-3.5" />
                Reverse-Engineer SP Video (1-Feature)
              </button>
              <button
                onClick={() => {
                  onGenerateUpgrade(
                    ad,
                    `Reverse-engineer ${ad.brand_name}'s video on '${ad.search_keyword}' into a 15-second Sponsored Brands Video (16:9 muted autoplay, 0-3s scroll-stop proof hook, legible captions, zero letterboxing).`,
                    "Sponsored Brands Video"
                  );
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#137A4B] hover:bg-[#0A5C36] text-white text-xs font-bold cursor-pointer transition-colors"
              >
                <Clapperboard className="w-3.5 h-3.5" />
                Reverse-Engineer SB Video (15s)
              </button>
              <button
                onClick={() => {
                  onGenerateUpgrade(ad, analysis.sb_upgrade_brief, "Sponsored Brand");
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer transition-colors"
              >
                <Wand2 className="w-3.5 h-3.5" />
                Generate Better Sponsored Brand
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
