"use client";

import React, { useState } from "react";
import {
  ArrowRight,
  Camera,
  Check,
  CheckCircle2,
  Clapperboard,
  Copy,
  FileCode2,
  Film,
  Lightbulb,
  Loader2,
  Play,
  Rocket,
  Search,
  Sparkles,
  Wand2,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { BrandPlaybook, ScrapedAd } from "@/lib/types";

interface BrandPlaybookPanelProps {
  ads: ScrapedAd[];
  onRefresh: () => Promise<void>;
  onInspectAd: (ad: ScrapedAd) => void;
  onLaunchStudio: (
    brief: string,
    targetFormat: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video",
    referenceAdIds: string[]
  ) => void;
  onOpenApprovals: () => void;
}

const PRESETS = [
  { brand: "Moodclue", product: "Gracie West Dish Cloth", asin: "B0GRACIE01" },
  { brand: "Healthy Earth Snacks", product: "Healthy Snacks Variety Pack", asin: "B0HLTHY01" },
  { brand: "Nike", product: "Running Shoes", asin: "B0NIKE001" },
];

export function BrandPlaybookPanel({
  ads,
  onRefresh,
  onInspectAd,
  onLaunchStudio,
  onOpenApprovals,
}: BrandPlaybookPanelProps) {
  const [brandName, setBrandName] = useState("Moodclue");
  const [productName, setProductName] = useState("Gracie West Dish Cloth");
  const [asin, setAsin] = useState("");
  const [runLiveScrape, setRunLiveScrape] = useState(false);
  const [loading, setLoading] = useState(false);
  const [producing, setProducing] = useState(false);
  const [playbook, setPlaybook] = useState<BrandPlaybook | null>(null);
  const [producedNotice, setProducedNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copiedMd, setCopiedMd] = useState(false);
  const [showMd, setShowMd] = useState(false);

  async function runPlaybook(
    customBrand?: string,
    customProduct?: string,
    customAsin?: string,
    liveOverride?: boolean
  ) {
    const b = (customBrand ?? brandName).trim();
    const p = (customProduct ?? productName).trim();
    if (!b || !p) return;
    setLoading(true);
    setError(null);
    setProducedNotice(null);
    try {
      const res = await api.reverseEngineerBrand({
        brand_name: b,
        product_name: p,
        asin: (customAsin ?? asin).trim() || undefined,
        marketplace: "US",
        run_live_scrape: liveOverride ?? runLiveScrape,
      });
      setPlaybook(res);
      if (liveOverride ?? runLiveScrape) {
        await onRefresh();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to build reverse-engineering playbook");
    } finally {
      setLoading(false);
    }
  }

  async function handleProduceNow(targetFormat: "Sponsored Brands Video" | "Sponsored Products Video") {
    if (!playbook) return;
    setProducing(true);
    setError(null);
    try {
      const brief =
        targetFormat === "Sponsored Products Video"
          ? playbook.sp_video_brief
          : playbook.sb_video_brief;
      const gen = await api.generateCreatives({
        prompt: brief,
        brand_name: playbook.brand_name,
        ad_type: targetFormat,
        reference_ad_ids: playbook.reference_ad_ids,
        asset_ids: playbook.brand_assets.map((a) => a.asset_id).slice(0, 2),
        provider: "mock",
        num_variants: 2,
      });
      await onRefresh();
      setProducedNotice(
        `Produced ${gen.variants.length} improved ${targetFormat} variants for ${playbook.brand_name} — ready to Approve & Upload to Amazon!`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Creative production failed");
    } finally {
      setProducing(false);
    }
  }

  async function handleCopyMasterMd() {
    if (!playbook) return;
    try {
      await navigator.clipboard.writeText(playbook.master_video_md);
      setCopiedMd(true);
      setTimeout(() => setCopiedMd(false), 1800);
    } catch {
      // ignore clipboard errors
    }
  }

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border-2 border-[#0A5C36]/35 shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-[#137A4B] text-white flex items-center justify-center shrink-0">
            <Rocket className="w-4 h-4" />
          </div>
          <div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg font-bold uppercase tracking-wide leading-tight">
              Brand &amp; Product Reverse-Engineering Launcher
            </h2>
            <p className="text-[11px] text-[#C8DDD0]">
              Enter any Brand + Product → Expand Category Keywords → Reverse-Engineer Winning Videos (VIDEO.md) → Produce, Approve &amp; Upload to Amazon
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {PRESETS.map((p) => (
            <button
              key={p.brand}
              type="button"
              onClick={() => {
                setBrandName(p.brand);
                setProductName(p.product);
                setAsin(p.asin);
                runPlaybook(p.brand, p.product, p.asin, false);
              }}
              className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-white/12 hover:bg-[#137A4B] text-white transition-colors cursor-pointer"
            >
              {p.brand} · {p.product}
            </button>
          ))}
        </div>
      </div>

      {/* Form Row */}
      <div className="p-4 bg-white border-b border-[#DCE3DC]">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            runPlaybook();
          }}
          className="grid grid-cols-1 md:grid-cols-12 gap-2.5 items-end"
        >
          <div className="md:col-span-3">
            <label className="block text-[10px] font-bold uppercase tracking-wider text-[#4C5F55] mb-1">
              Brand Name
            </label>
            <input
              value={brandName}
              onChange={(e) => setBrandName(e.target.value)}
              placeholder="e.g. Nike, Moodclue, Healthy Earth Snacks"
              className="w-full rounded-xl border border-[#CFD8D0] bg-[#FAFBF9] px-3 py-2 text-xs text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />
          </div>
          <div className="md:col-span-4">
            <label className="block text-[10px] font-bold uppercase tracking-wider text-[#4C5F55] mb-1">
              Product Name / Category
            </label>
            <input
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="e.g. Running Shoes, Gracie West Dish Cloth"
              className="w-full rounded-xl border border-[#CFD8D0] bg-[#FAFBF9] px-3 py-2 text-xs text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-[10px] font-bold uppercase tracking-wider text-[#4C5F55] mb-1">
              ASIN (Optional)
            </label>
            <input
              value={asin}
              onChange={(e) => setAsin(e.target.value)}
              placeholder="B0..."
              className="w-full rounded-xl border border-[#CFD8D0] bg-[#FAFBF9] px-3 py-2 text-xs font-mono text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />
          </div>
          <div className="md:col-span-3 flex items-center gap-2">
            <label className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#3C4F45] cursor-pointer shrink-0">
              <input
                type="checkbox"
                checked={runLiveScrape}
                onChange={(e) => setRunLiveScrape(e.target.checked)}
                className="accent-[#0A5C36]"
              />
              Live Pull
            </label>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
            >
              {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
              {loading ? "Reverse-Engineering..." : "Reverse-Engineer"}
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-2.5 text-xs text-rose-900 bg-rose-50 border border-rose-200 rounded-xl px-3 py-2">
            {error}
          </div>
        )}
      </div>

      {/* Playbook Results */}
      {playbook && (
        <div className="p-5 space-y-5">
          {/* 1. Expanded Keywords & Category Production Verdict */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[10px] font-bold uppercase tracking-wider text-[#063B23] mr-1">
                Target Keyword Clusters:
              </span>
              {playbook.keyword_clusters.map((kc, idx) => (
                <span
                  key={idx}
                  title={kc.intent}
                  className="inline-flex items-center gap-1 text-[11px] px-2.5 py-0.5 rounded-full bg-[#EDF5F0] border border-[#C6DDCE] text-[#063B23] font-semibold"
                >
                  <span className="text-[9px] uppercase text-[#4E685B]">{kc.cluster}:</span> {kc.keyword}
                </span>
              ))}
            </div>
            <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-[#1C2421] text-[#A8D5BA]">
              Category Winners Made~: {playbook.winning_production_mix}
            </span>
          </div>

          {/* 2. Creative Improvement Hypothesis + 1-Click Produce -> Approve -> Upload CTA */}
          <div className="rounded-2xl bg-[#EDF5F0] border-2 border-[#0A5C36]/35 p-4 space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1.5 max-w-3xl">
                <div className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#0A5C36] text-white">
                  <Lightbulb className="w-3 h-3" />
                  Creative Improvement Hypothesis
                </div>
                <h3 className="text-sm font-bold text-[#063B23]">
                  {playbook.improvement_hypothesis.headline}
                </h3>
                <p className="text-xs text-[#2B3D34] leading-relaxed">
                  <strong>What&apos;s Working Now:</strong> {playbook.improvement_hypothesis.why_competitors_win}
                </p>
                <p className="text-xs text-[#063B23] leading-relaxed">
                  <strong>Our Improvement Hypothesis:</strong> {playbook.improvement_hypothesis.where_we_beat_them}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => handleProduceNow("Sponsored Brands Video")}
                  disabled={producing}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer shadow-xs disabled:opacity-60"
                >
                  {producing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Clapperboard className="w-4 h-4" />}
                  Produce Improved SB Videos Now
                </button>
                <button
                  type="button"
                  onClick={() => handleProduceNow("Sponsored Products Video")}
                  disabled={producing}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-[#1C2421] hover:bg-[#063B23] text-[#F8F6F0] text-xs font-bold cursor-pointer disabled:opacity-60"
                >
                  <Film className="w-4 h-4" />
                  Produce SP Feature Videos
                </button>
                <button
                  type="button"
                  onClick={() =>
                    onLaunchStudio(playbook.sb_banner_brief, "Sponsored Brand", playbook.reference_ad_ids)
                  }
                  className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-white border border-[#0A5C36] text-[#063B23] hover:bg-[#0A5C36] hover:text-white text-xs font-bold cursor-pointer"
                >
                  <Wand2 className="w-3.5 h-3.5" />
                  Customize in AI Studio
                </button>
              </div>
            </div>

            {/* 3-Step Approval -> Amazon Upload Path */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2 pt-2 border-t border-[#C6DDCE]">
              {playbook.improvement_hypothesis.approval_to_amazon_steps.map((step, i) => (
                <div key={i} className="flex items-center gap-1.5 text-[11px] font-semibold text-[#1C2421]">
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                  <span>{step}</span>
                </div>
              ))}
            </div>

            {producedNotice && (
              <div className="rounded-xl bg-white border border-[#0A5C36] px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-[#063B23]">
                <span className="font-bold flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-[#0A5C36]" />
                  {producedNotice}
                </span>
                <button
                  type="button"
                  onClick={onOpenApprovals}
                  className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
                >
                  Review, Approve &amp; Upload to Amazon <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>

          {/* 3. Winning Competitor Ads & Videos Found */}
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[#063B23]">
                Winning Competitor Ads &amp; Videos Reverse-Engineered ({playbook.winning_ads.length})
              </h4>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setShowMd((v) => !v)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-[#1C2421] text-[#A8D5BA] cursor-pointer"
                >
                  <FileCode2 className="w-3.5 h-3.5" />
                  {showMd ? "Hide Master VIDEO.md" : `Master VIDEO.md (~${playbook.videomd_token_estimate} tok)`}
                </button>
                <button
                  type="button"
                  onClick={handleCopyMasterMd}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-white border border-[#CFD8D0] text-[#063B23] cursor-pointer"
                >
                  {copiedMd ? <Check className="w-3.5 h-3.5 text-[#0A5C36]" /> : <Copy className="w-3.5 h-3.5" />}
                  {copiedMd ? "Copied" : "Copy VIDEO.md"}
                </button>
              </div>
            </div>

            {showMd && (
              <pre className="text-[11px] font-mono bg-[#1C2421] text-[#DCECE2] rounded-xl p-3.5 max-h-60 overflow-y-auto whitespace-pre-wrap leading-relaxed border border-[#0A5C36]">
                {playbook.master_video_md}
              </pre>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
              {playbook.winning_ads.map((w) => {
                const fullAd = ads.find((a) => a.id === w.ad_id);
                return (
                  <div
                    key={w.ad_id}
                    onClick={() => fullAd && onInspectAd(fullAd)}
                    className="rounded-xl bg-white border border-[#DCE3DC] hover:border-[#0A5C36] p-3 flex flex-col justify-between gap-2 cursor-pointer transition-colors"
                  >
                    <div className="space-y-2">
                      <div className="relative rounded-lg overflow-hidden aspect-[16/10] bg-[#1C2421]">
                        <img
                          src={resolveMediaUrl(w.image_url)}
                          alt={w.headline}
                          className="w-full h-full object-cover"
                        />
                        {w.video_url && (
                          <span className="absolute top-1.5 left-1.5 inline-flex items-center gap-1 text-[9px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                            <Play className="w-2.5 h-2.5 fill-current" /> Live MP4
                          </span>
                        )}
                      </div>
                      <div>
                        <div className="flex items-center justify-between gap-1 text-[10px]">
                          <span className="font-bold text-[#063B23] truncate">{w.brand_name}</span>
                          <span className="font-mono text-[#5B6B63] shrink-0">{w.search_keyword}</span>
                        </div>
                        <div className="text-xs font-bold text-[#1C2421] line-clamp-2 mt-0.5">
                          {w.headline}
                        </div>
                      </div>
                    </div>
                    <div className="pt-2 border-t border-[#EDF2EE] space-y-1 text-[10px]">
                      <div className="font-semibold text-[#0A5C36]">{w.production_mix_verdict}</div>
                      <div className="text-[#4F6057] line-clamp-2">
                        <strong>Beat Them:</strong> {w.top_improvement}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* 4. Master Shot-by-Shot Remake Plan (rea-video pattern) */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {playbook.master_shots.map((shot) => (
              <div
                key={shot.shot_number}
                className="rounded-xl bg-[#1C2421] text-[#F8F6F0] border border-[#0A5C36] p-3.5 space-y-2"
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[11px] font-mono font-bold text-[#A8D5BA]">
                    S0{shot.shot_number} · {shot.timestamp}
                  </span>
                  <span className="text-[9px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#137A4B] text-white">
                    {shot.remake_method.replace("_", " ")}
                  </span>
                </div>
                <div className="text-xs font-bold text-white">{shot.phase}</div>
                <div className="flex items-start gap-1.5 text-[10px] text-[#CBE0D2]">
                  <Camera className="w-3 h-3 text-[#A8D5BA] shrink-0 mt-0.5" />
                  <span>
                    {shot.camera_spec} · {shot.lighting_setup}
                  </span>
                </div>
                <p className="text-[11px] text-[#DCECE2] leading-relaxed bg-black/30 rounded-lg p-2.5 border border-white/10">
                  {shot.remake_blueprint}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
