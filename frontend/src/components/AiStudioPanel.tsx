"use client";

import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  CloudUpload,
  Link2,
  Loader2,
  Sparkles,
  Wand2,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { BrandAsset, CreativeVariant, ScrapedAd } from "@/lib/types";

interface AiStudioPanelProps {
  creatives: CreativeVariant[];
  ads: ScrapedAd[];
  assets: BrandAsset[];
  selectedReferenceIds: string[];
  selectedAssetIds: string[];
  prefillPrompt?: string | null;
  prefillAdType?: string | null;
  onToggleReference: (id: string) => void;
  onRefresh: () => Promise<void>;
  onOpenDiscussion: (creative: CreativeVariant) => void;
  compact?: boolean;
}

const STATUS_BADGES: Record<string, string> = {
  pending: "bg-amber-100 text-amber-900",
  approved: "bg-emerald-100 text-emerald-900",
  not_approved: "bg-rose-100 text-rose-900",
  published: "bg-[#0A5C36] text-white",
};

export function AiStudioPanel({
  creatives,
  ads,
  assets,
  selectedReferenceIds,
  selectedAssetIds,
  prefillPrompt,
  prefillAdType,
  onToggleReference,
  onRefresh,
  onOpenDiscussion,
  compact = false,
}: AiStudioPanelProps) {
  const [prompt, setPrompt] = useState(
    "Create a Sponsored Brand ad for an eco-friendly backpack in a rugged outdoor lifestyle setting. Hero product, natural scenery, trustworthy and premium tone."
  );
  const [brandName, setBrandName] = useState("Everleaf Outdoor Gear");
  const [adType, setAdType] = useState("Sponsored Brand");
  const [provider, setProvider] = useState<"mock" | "gemini" | "openai">("mock");
  const [generating, setGenerating] = useState(false);
  const [publishingId, setPublishingId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (prefillPrompt) {
      setPrompt(prefillPrompt);
    }
    if (prefillAdType) {
      setAdType(prefillAdType);
    }
  }, [prefillPrompt, prefillAdType]);

  const visibleCreatives = compact ? creatives.slice(0, 2) : creatives;

  async function handleGenerate() {
    if (!prompt.trim()) return;
    setGenerating(true);
    setFeedback(null);
    try {
      const res = await api.generateCreatives({
        prompt: prompt.trim(),
        brand_name: brandName,
        ad_type: adType,
        reference_ad_ids: selectedReferenceIds,
        asset_ids: selectedAssetIds,
        provider,
        num_variants: 2,
      });
      setFeedback(
        res.credits_spent > 0
          ? `Produced ${res.variants.length} video creative(s) (${res.credits_spent} usage tokens • 80%+ margin). Share approval links or approve before pushing to Amazon Ads.`
          : `Generated ${res.variants.length} static creative(s) (0 tokens — included in $1/mo access). Share approval links or approve before pushing to Amazon Ads.`
      );
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  }

  async function handlePublishAmazon(creative: CreativeVariant) {
    setPublishingId(creative.id);
    setFeedback(null);
    try {
      const log = await api.publishToAmazon({
        creative_id: creative.id,
        campaign_id: "cmp_bottle_school_01",
        ad_group_id: "adg_school_exact",
        marketplace: "US",
        require_approval: false,
      });
      setFeedback(
        `Pushed "${creative.headline}" to Amazon Ads (Job ${log.job_id} — ${log.status}).`
      );
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Amazon Ads upload failed");
    } finally {
      setPublishingId(null);
    }
  }

  function handleCopyReviewLink(creative: CreativeVariant) {
    const origin = typeof window !== "undefined" ? window.location.origin : "";
    const link = `${origin}/review/${creative.share_token}`;
    navigator.clipboard?.writeText(link);
    setCopiedId(creative.id);
    setFeedback(`Copied shareable approval link (${link}) — paste into Monday.com, Notion, or Slack.`);
    setTimeout(() => setCopiedId(null), 1800);
  }

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden flex flex-col">
      {/* Header */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-4 py-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#A8D5BA]" />
          <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg tracking-wide font-bold uppercase">
            3) AI Studio
          </h2>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[11px] text-[#C8DDD0]">Model:</span>
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value as "mock" | "gemini" | "openai")}
            className="text-xs font-semibold bg-[#137A4B] text-white border border-white/20 rounded-lg px-2.5 py-1"
          >
            <option value="mock">Demo Studio</option>
            <option value="gemini">Google Gemini</option>
            <option value="openai">OpenAI</option>
          </select>
        </div>
      </div>

      {feedback && (
        <div className="px-4 py-2 bg-[#E9F3EC] border-b border-[#CBE0D2] text-xs text-[#063B23] font-medium flex items-center gap-1.5">
          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
          {feedback}
        </div>
      )}

      <div className="p-4 grid grid-cols-1 xl:grid-cols-12 gap-4">
        {/* Left: Prompt & Reference Controls */}
        <div className="xl:col-span-5 flex flex-col justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-1.5 mb-2.5">
              {[
                "Sponsored Brand",
                "Sponsored Brands Video",
                "Sponsored Products Video",
                "Sponsored Display",
              ].map((fmt) => (
                <button
                  key={fmt}
                  type="button"
                  onClick={() => setAdType(fmt)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border cursor-pointer transition-colors ${
                    adType === fmt
                      ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                      : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                  }`}
                >
                  {fmt === "Sponsored Products Video" ? "SP Video (1-Feature)" : fmt}
                </button>
              ))}
            </div>

            <label className="block text-xs font-bold text-[#1C2421] mb-1.5">
              Describe your creative prompt ({adType})
            </label>
            <textarea
              rows={compact ? 4 : 5}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              className="w-full rounded-xl border border-[#CED7D0] bg-white p-3 text-xs leading-relaxed text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />

            {!compact && (
              <div className="grid grid-cols-2 gap-2 mt-2.5">
                <div>
                  <label className="block text-[11px] font-semibold text-[#4F6057] mb-1">
                    Brand Name
                  </label>
                  <input
                    value={brandName}
                    onChange={(e) => setBrandName(e.target.value)}
                    className="w-full rounded-lg border border-[#CED7D0] bg-white px-2.5 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-[#4F6057] mb-1">
                    Amazon Format
                  </label>
                  <select
                    value={adType}
                    onChange={(e) => setAdType(e.target.value)}
                    className="w-full rounded-lg border border-[#CED7D0] bg-white px-2.5 py-1.5 text-xs"
                  >
                    <option value="Sponsored Brand">Sponsored Brand</option>
                    <option value="Sponsored Display">Sponsored Display</option>
                    <option value="Sponsored Brands Video">Sponsored Brands Video</option>
                    <option value="Sponsored Products Video">Sponsored Products Video (1 Feature/Video)</option>
                    <option value="Sponsored Products">Sponsored Products</option>
                  </select>
                </div>
              </div>
            )}

            {/* Reference Ads thumbnails */}
            <div className="mt-3">
              <div className="flex items-center justify-between text-xs font-bold text-[#1C2421] mb-1.5">
                <span>Reference Ads ({selectedReferenceIds.length} selected)</span>
                <span className="text-[11px] font-normal text-[#56685F]">
                  Assets linked: {selectedAssetIds.length}/{assets.length}
                </span>
              </div>
              <div className="flex items-center gap-2 overflow-x-auto pb-1">
                {ads.slice(0, 4).map((ad) => {
                  const active = selectedReferenceIds.includes(ad.id);
                  return (
                    <button
                      key={ad.id}
                      type="button"
                      onClick={() => onToggleReference(ad.id)}
                      title={`Toggle reference: ${ad.headline}`}
                      className={`relative w-14 h-12 rounded-lg overflow-hidden border shrink-0 cursor-pointer transition-all ${
                        active
                          ? "border-[#0A5C36] ring-2 ring-[#0A5C36]"
                          : "border-[#D5DDD6] opacity-80 hover:opacity-100"
                      }`}
                    >
                      <img
                        src={resolveMediaUrl(ad.image_url)}
                        alt={ad.brand_name}
                        className="w-full h-full object-cover"
                      />
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="pt-2 border-t border-[#E6EBE4] space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-[#4B5B53]">Usage Token Cost</span>
              {adType.toLowerCase().includes("video") ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[#0A5C36] text-white font-bold text-[11px]">
                  <Sparkles className="w-3 h-3" /> 50 Tokens ($5.00 · Video Asset)
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 font-bold text-[11px]">
                  0 Tokens · Included in $1/mo
                </span>
              )}
            </div>
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="w-full py-2.5 px-4 rounded-xl bg-[#063B23] hover:bg-[#0A5C36] text-[#F8F6F0] text-sm font-bold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60 shadow-sm"
            >
              {generating ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Wand2 className="w-4 h-4" />
              )}
              {generating ? "Generating Variants..." : "Generate Creatives"}
            </button>
          </div>
        </div>

        {/* Right: Generated Creatives Preview */}
        <div className="xl:col-span-7 flex flex-col">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-bold text-[#1C2421]">
              Generated Creatives ({creatives.length})
            </h3>
            <span className="text-[11px] text-[#586A61]">
              Approve in-app or share link → Push to Amazon Ads
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 flex-1">
            {visibleCreatives.map((creative) => (
              <div
                key={creative.id}
                className="rounded-xl border border-[#D8E0D8] bg-white overflow-hidden flex flex-col justify-between shadow-2xs"
              >
                <div className="p-3 pb-2">
                  <div className="flex items-center justify-between gap-1 mb-1.5">
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                      {creative.ad_type}
                    </span>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full capitalize ${
                        STATUS_BADGES[creative.approval_status] || "bg-amber-100 text-amber-900"
                      }`}
                    >
                      {creative.approval_status.replace("_", " ")}
                    </span>
                  </div>
                  <div className="text-sm font-bold text-[#1C2421] leading-tight">
                    {creative.headline}
                  </div>
                  <div className="text-[11px] text-[#52625A] mt-0.5 line-clamp-2">
                    {creative.body_copy}
                  </div>
                </div>

                <div className="relative mx-3 rounded-lg overflow-hidden aspect-[16/10] bg-[#1C2421]">
                  <img
                    src={resolveMediaUrl(creative.image_url)}
                    alt={creative.headline}
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute bottom-1.5 left-1.5 px-2 py-0.5 rounded bg-[#063B23]/85 text-[#F8F6F0] text-[10px] font-bold uppercase tracking-wide">
                    {creative.brand_name}
                  </div>
                </div>

                <div className="p-3 pt-2.5 flex items-center justify-between gap-1.5">
                  <button
                    onClick={() => handleCopyReviewLink(creative)}
                    title="Copy review link for Monday.com or Notion"
                    className="inline-flex items-center justify-center gap-1 py-1.5 px-2 rounded-lg border border-[#C9D4CB] hover:border-[#0A5C36] bg-[#F8F6F0] text-[#063B23] text-[11px] font-semibold transition-colors cursor-pointer"
                  >
                    <Link2 className="w-3.5 h-3.5" />
                    {copiedId === creative.id ? "Copied" : "Link"}
                  </button>
                  <button
                    onClick={() => onOpenDiscussion(creative)}
                    className="flex-1 inline-flex items-center justify-center gap-1 py-1.5 px-2 rounded-lg border border-[#C9D4CB] hover:border-[#0A5C36] bg-white text-[#063B23] text-[11px] font-semibold transition-colors cursor-pointer"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => handlePublishAmazon(creative)}
                    disabled={publishingId === creative.id}
                    className="flex-1 inline-flex items-center justify-center gap-1 py-1.5 px-2 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white text-[11px] font-semibold transition-colors cursor-pointer disabled:opacity-60"
                  >
                    {publishingId === creative.id ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <CloudUpload className="w-3.5 h-3.5" />
                    )}
                    Push Amazon
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
