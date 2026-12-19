"use client";

import React, { useEffect, useState } from "react";
import {
  ArrowUpRight,
  Camera,
  Check,
  CheckCircle2,
  Clapperboard,
  Copy,
  Cpu,
  Database,
  Download,
  Eye,
  ExternalLink,
  FileCode2,
  Film,
  FolderOpen,
  Loader2,
  MessageSquare,
  Play,
  Send,
  ShieldCheck,
  Sparkles,
  Star,
  Sun,
  VolumeX,
  Wand2,
  X,
} from "lucide-react";
import { API_BASE, api, resolveMediaUrl } from "@/lib/api";
import type { AdAnalysis, AdChatResponse, BrandAsset, ReaFrameForensics, ScrapedAd, VideoMdExport } from "@/lib/types";

const PRODUCTION_BADGE: Record<string, { label: string; cls: string }> = {
  live_action: { label: "Live Action", cls: "bg-emerald-500/20 text-emerald-200 border-emerald-400/40" },
  ai_generated: { label: "AI Video", cls: "bg-violet-500/25 text-violet-200 border-violet-400/40" },
  "3d_render": { label: "3D Render", cls: "bg-sky-500/25 text-sky-200 border-sky-400/40" },
  code_template: { label: "Code / Overlay", cls: "bg-amber-500/25 text-amber-200 border-amber-400/40" },
  still_motion: { label: "Still Motion", cls: "bg-slate-500/25 text-slate-200 border-slate-400/40" },
};

const REMAKE_LABEL: Record<string, string> = {
  film_live: "Shooting Plan",
  ai_video_gen: "AI Video Prompt",
  code_overlay: "Remotion / Caption Spec",
  ken_burns_still: "Ken Burns Spec",
};

interface AdAnalysisModalProps {
  ad: ScrapedAd | null;
  assets?: BrandAsset[];
  onClose: () => void;
  onGenerateUpgrade: (
    ad: ScrapedAd,
    brief: string,
    targetFormat: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video",
    matchedAssetIds?: string[]
  ) => void;
}

export function AdAnalysisModal({ ad, assets = [], onClose, onGenerateUpgrade }: AdAnalysisModalProps) {
  const [analysis, setAnalysis] = useState<AdAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [scanningAi, setScanningAi] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatReply, setChatReply] = useState<AdChatResponse | null>(null);
  const [videoMd, setVideoMd] = useState<VideoMdExport | null>(null);
  const [showVideoMd, setShowVideoMd] = useState(false);
  const [loadingVideoMd, setLoadingVideoMd] = useState(false);
  const [reaForensics, setReaForensics] = useState<ReaFrameForensics | null>(null);
  const [loadingRea, setLoadingRea] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    if (!ad) {
      setAnalysis(null);
      setChatReply(null);
      setChatQuestion("");
      setVideoMd(null);
      setShowVideoMd(false);
      setReaForensics(null);
      return;
    }
    setLoading(true);
    setError(null);
    setChatReply(null);
    setVideoMd(null);
    setShowVideoMd(false);
    setReaForensics(null);
    api
      .getAdAnalysis(ad.id)
      .then((data) => setAnalysis(data))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analysis"))
      .finally(() => setLoading(false));
  }, [ad]);

  async function ensureVideoMd(): Promise<VideoMdExport | null> {
    if (!ad) return null;
    if (videoMd) return videoMd;
    setLoadingVideoMd(true);
    try {
      const pkg = await api.getAdVideoMd(ad.id);
      setVideoMd(pkg);
      return pkg;
    } catch {
      return null;
    } finally {
      setLoadingVideoMd(false);
    }
  }

  async function handleCopyText(key: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1800);
    } catch {
      // ignore clipboard errors
    }
  }

  async function handleCopyVideoMd() {
    const pkg = await ensureVideoMd();
    if (pkg) {
      await handleCopyText("videomd", pkg.video_md);
    }
  }

  async function handleToggleVideoMd() {
    if (!showVideoMd) {
      await ensureVideoMd();
    }
    setShowVideoMd((prev) => !prev);
  }

  async function handleChatWithAd(customQuestion?: string) {
    if (!ad) return;
    const q = (customQuestion ?? chatQuestion).trim();
    if (!q) return;
    setChatLoading(true);
    setError(null);
    try {
      const reply = await api.chatWithAd(ad.id, { question: q });
      setChatReply(reply);
      if (!customQuestion) setChatQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to chat with this ad");
    } finally {
      setChatLoading(false);
    }
  }

  async function handleRunLiveVideoAi() {
    if (!ad) return;
    setScanningAi(true);
    setError(null);
    try {
      const deep = await api.runVideoAiScan(ad.id);
      setAnalysis(deep);
      if (ad.video_url) {
        setLoadingRea(true);
        api
          .runReaDecompose(ad.id)
          .then((res) => setReaForensics(res))
          .catch(() => null)
          .finally(() => setLoadingRea(false));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Video AI scan failed");
    } finally {
      setScanningAi(false);
    }
  }

  async function handleRunReaForensics() {
    if (!ad || !ad.video_url) return;
    setLoadingRea(true);
    setError(null);
    try {
      const res = await api.runReaDecompose(ad.id);
      setReaForensics(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OpenCV MP4 decomposition failed");
    } finally {
      setLoadingRea(false);
    }
  }

  if (!ad) return null;

  const isVideo = ad.ad_type.toLowerCase().includes("video") || Boolean(ad.video_url);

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
          <div className="min-w-0">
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
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide mt-1.5 leading-tight break-words">
              {ad.brand_name} — Video AI Frame Breakdown &amp; Database Benchmark
            </h2>
          </div>
          <button
            onClick={onClose}
            aria-label="Close analysis"
            className="p-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white cursor-pointer shrink-0"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="p-5 sm:p-6 overflow-y-auto overflow-x-hidden space-y-5 flex-1">
          {/* Top Summary: Video Player + Video AI & Database Benchmark */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
            {/* Left: Playable Video / Creative Preview */}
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
                <h3 className="text-sm font-bold text-[#1C2421] mt-3 leading-snug break-words">
                  {ad.headline}
                </h3>
                <p className="text-xs text-[#54645C] mt-1 break-words">{ad.subheadline}</p>
              </div>

              <div className="mt-3 pt-3 border-t border-[#EDF1ED] space-y-2 text-xs">
                <div className="flex flex-wrap items-center gap-2 text-[#1C2421] font-semibold">
                  {ad.rating && (
                    <span className="inline-flex items-center gap-0.5">
                      <Star className="w-3.5 h-3.5 fill-amber-500 text-amber-500" />
                      {ad.rating}
                      {ad.review_count ? ` (${ad.review_count.toLocaleString()})` : ""}
                    </span>
                  )}
                  {ad.price_display && <span className="text-[#0A5C36] font-bold">{ad.price_display}</span>}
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

            {/* Right: Video AI Intelligence & Database Benchmark (ZERO Spend/CTR guesses!) */}
            <div className="lg:col-span-8 min-w-0 flex flex-col justify-between gap-3">
              {loading ? (
                <div className="flex-1 bg-white rounded-xl border border-[#D8E0D8] p-8 flex items-center justify-center gap-2 text-sm text-[#4F6057]">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading Video AI &amp; database benchmark...
                </div>
              ) : error || !analysis ? (
                <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-xs text-rose-900">
                  {error || "Unable to analyze this ad."}
                </div>
              ) : (
                <>
                  {/* 3 Honest Video AI & Database Corpus Tiles */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <Cpu className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Video AI Model
                      </div>
                      <div className="text-sm font-bold text-[#063B23] mt-1.5">
                        {analysis.video_ai_engine === "gemini_multimodal_live"
                          ? "Gemini Vision (Live)"
                          : "Pattern AI + Vision Ready"}
                      </div>
                      <button
                        onClick={handleRunLiveVideoAi}
                        disabled={scanningAi}
                        className="mt-2 inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-1 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white cursor-pointer disabled:opacity-60"
                      >
                        {scanningAi ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <Eye className="w-3 h-3" />
                        )}
                        {scanningAi ? "Scanning Frames..." : "Run Frame-by-Frame AI"}
                      </button>
                      {ad.video_url && (
                        <button
                          onClick={handleRunReaForensics}
                          disabled={loadingRea}
                          className="mt-1.5 inline-flex items-center gap-1 text-[10px] font-bold px-2 py-1 rounded-lg border border-[#0A5C36]/30 bg-[#EDF5F0] hover:bg-[#DCECE3] text-[#063B23] cursor-pointer disabled:opacity-60"
                        >
                          {loadingRea ? <Loader2 className="w-3 h-3 animate-spin" /> : <Film className="w-3 h-3" />}
                          {loadingRea ? "Decoding MP4..." : "OpenCV Shot Forensics"}
                        </button>
                      )}
                    </div>

                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <Database className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Video Database Corpus
                      </div>
                      <div className="text-xl font-bold text-[#0A5C36] mt-1">
                        {analysis.database_corpus.total_videos_indexed} Videos
                      </div>
                      <div className="text-[11px] text-[#5B6B63] mt-0.5 break-words">
                        {analysis.database_corpus.unique_brands_indexed} brands · {analysis.database_corpus.same_keyword_peers} peers on keyword
                      </div>
                    </div>

                    <div className="min-w-0 bg-white rounded-xl border border-[#D8E0D8] p-3.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#56685F]">
                        <ShieldCheck className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        Amazon Spec Readiness
                      </div>
                      <div className="text-xl font-bold text-[#1C2421] mt-1">
                        {analysis.video_breakdown.hook_score}/100
                      </div>
                      <div className="text-[11px] text-[#5B6B63] mt-0.5 break-words">
                        {analysis.video_breakdown.product_frame_coverage_pct}% Product Frame · {analysis.video_breakdown.aspect_ratio}
                      </div>
                    </div>
                  </div>

                  {/* What the Video AI Sees */}
                  <div className="bg-white rounded-xl border border-[#D8E0D8] p-4 min-w-0 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-xs font-bold uppercase tracking-wider text-[#063B23] flex items-center gap-1.5">
                        <Eye className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                        What the Video AI Detects &amp; How It Benchmarks
                      </div>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#EDF5F0] text-[#063B23]">
                        {analysis.video_ai_model}
                      </span>
                    </div>
                    <p className="text-xs text-[#28352F] leading-relaxed">{analysis.video_ai_summary}</p>
                    {reaForensics && (
                      <div className="mt-3 rounded-xl bg-[#072B19] text-[#F1F5F2] p-3.5 space-y-2.5 border border-[#145334]">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-300">
                            Measured OpenCV MP4 Stream ({reaForensics.width}×{reaForensics.height} · {reaForensics.fps}fps · {reaForensics.total_frames} frames · {reaForensics.shots_count} cuts · {reaForensics.cuts_per_minute}/min)
                          </span>
                          <button
                            onClick={() => handleCopyText("omni", reaForensics.gemini_omni_remake_prompt)}
                            className="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-200 cursor-pointer"
                          >
                            {copiedKey === "omni" ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                            {copiedKey === "omni" ? "Copied Omni Prompt" : "Copy Gemini Omni [0-15s] Prompt"}
                          </button>
                        </div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-1.5 max-h-40 overflow-y-auto pr-1">
                          {reaForensics.shots.map((s) => (
                            <div key={s.shot_index} className="rounded-lg bg-white/5 border border-white/10 px-2.5 py-1.5 text-[11px]">
                              <div className="flex items-center justify-between font-mono text-emerald-200 font-bold">
                                <span>S{String(s.shot_index).padStart(2, "0")} {s.start_s.toFixed(1)}–{s.end_s.toFixed(1)}s</span>
                                <span>{s.duration_s.toFixed(1)}s</span>
                              </div>
                              <div className="text-[10px] text-slate-300 truncate">
                                {s.camera_motion} · flow {s.optical_flow_px}px · {s.palette95_colors} colors
                              </div>
                            </div>
                          ))}
                        </div>
                        <div className="text-[11px] text-amber-200/95 space-y-0.5">
                          {reaForensics.exploitable_weaknesses.map((w, idx) => (
                            <div key={idx}>• {w}</div>
                          ))}
                        </div>
                      </div>
                    )}
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {analysis.visual_elements_detected.map((el, idx) => (
                        <span
                          key={idx}
                          className="inline-flex items-center gap-1 text-[11px] font-medium px-2.5 py-1 rounded-lg bg-[#F4F7F5] border border-[#DCE5DF] text-[#1C2421]"
                        >
                          <CheckCircle2 className="w-3 h-3 text-[#0A5C36] shrink-0" />
                          {el}
                        </span>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>

          {analysis && (
            <>
              {/* DATABASE BENCHMARK COMPARISON */}
              <div className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[#063B23] flex items-center gap-1.5">
                    <Database className="w-4 h-4 text-[#0A5C36]" />
                    Benchmarked Against Our Video Database &amp; Amazon Best Practices
                  </h3>
                  <span className="text-[11px] text-[#55665D]">
                    Comparing against {analysis.database_corpus.total_videos_indexed} indexed videos ({analysis.database_corpus.playable_mp4_videos} live MP4s)
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {analysis.database_comparisons.map((cmp, idx) => (
                    <div
                      key={idx}
                      className="min-w-0 rounded-xl bg-[#F8F9F7] border border-[#DFE6DF] p-3.5 space-y-1.5"
                    >
                      <div className="text-xs font-bold text-[#063B23]">{cmp.pattern_name}</div>
                      <p className="text-[11px] text-[#4C5E55] leading-snug">
                        <strong>DB Standard:</strong> {cmp.database_benchmark}
                      </p>
                      <p className="text-[11px] text-[#1C2421] leading-snug">
                        <strong>This Video:</strong> {cmp.this_video_status}
                      </p>
                      <p className="text-[11px] text-[#0A5C36] font-semibold leading-snug pt-1 border-t border-[#E6ECE6]">
                        <strong>Upgrade:</strong> {cmp.upgrade_action}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              {/* SHOT-BY-SHOT PRODUCTION FORENSICS, VIDEO.md EXPORT & 3-SLOT REVERSE-ENGINEERING */}
              <div className="bg-[#1C2421] text-[#F8F6F0] rounded-2xl p-5 border border-[#0A5C36] space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-white/15 pb-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white">
                        <Clapperboard className="w-3 h-3" />
                        Shot-by-Shot Forensics &amp; Remake Engine
                      </span>
                      {analysis.video_breakdown.production_mix_verdict && (
                        <span className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full bg-white/10 text-[#A8D5BA] border border-white/15">
                          Made~: {analysis.video_breakdown.production_mix_verdict}
                        </span>
                      )}
                    </div>
                    <h3 className="font-[family-name:var(--font-barlow-condensed)] text-xl font-bold uppercase tracking-wide mt-1">
                      Filmed vs. AI vs. Code Breakdown &amp; How to Remake Each Shot
                    </h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    <span className="px-2.5 py-1 rounded-lg bg-white/10 font-mono">
                      00:{String(analysis.video_breakdown.duration_seconds).padStart(2, "0")} · {analysis.video_breakdown.aspect_ratio}
                    </span>
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#0A5C36] font-semibold">
                      <VolumeX className="w-3 h-3" /> {analysis.video_breakdown.audio_behavior}
                    </span>
                    <button
                      type="button"
                      onClick={handleToggleVideoMd}
                      disabled={loadingVideoMd}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/15 hover:bg-white/25 text-white font-semibold cursor-pointer"
                    >
                      <FileCode2 className="w-3.5 h-3.5 text-[#A8D5BA]" />
                      {showVideoMd ? "Hide VIDEO.md" : `VIDEO.md (~${analysis.video_breakdown.videomd_token_estimate ?? 450} tok)`}
                    </button>
                    <button
                      type="button"
                      onClick={handleCopyVideoMd}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/10 hover:bg-white/20 text-[#D4E6DB] font-semibold cursor-pointer"
                    >
                      {copiedKey === "videomd" ? (
                        <Check className="w-3.5 h-3.5 text-emerald-300" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                      {copiedKey === "videomd" ? "Copied" : "Copy"}
                    </button>
                    <a
                      href={`${API_BASE}/api/v1/ads/${ad.id}/video-md?raw=true`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white font-semibold"
                    >
                      <Download className="w-3.5 h-3.5" /> .md
                    </a>
                  </div>
                </div>

                {/* Expandable Open VIDEO.md Layered Agent Spec */}
                {showVideoMd && videoMd && (
                  <div className="rounded-xl bg-black/55 border border-[#137A4B]/70 p-3.5 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                      <span className="font-mono text-[#A8D5BA] font-bold">
                        {videoMd.filename} · Open VIDEO.md v1 ({videoMd.token_estimate} est. tokens · MCP tool: get_ad_video_md)
                      </span>
                      <span className="text-[#C8DDD0]">
                        Observed visuals (seen) separated from inferred production methods (made~)
                      </span>
                    </div>
                    <pre className="text-[11px] font-mono text-[#DCECE2] overflow-x-auto max-h-60 overflow-y-auto whitespace-pre-wrap leading-relaxed bg-black/40 rounded-lg p-3 border border-white/10">
                      {videoMd.video_md}
                    </pre>
                  </div>
                )}

                {/* Shot-by-Shot Forensic Timeline & Per-Shot Remake Blueprints */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {analysis.video_breakdown.timeline_beats.map((beat, idx) => {
                    const prodKey = beat.production_method || "live_action";
                    const prodBadge = PRODUCTION_BADGE[prodKey] || PRODUCTION_BADGE.live_action;
                    const remakeTitle = REMAKE_LABEL[beat.remake_method || "film_live"] || "Remake Plan";
                    const copyId = `shot-${idx}`;
                    return (
                      <div
                        key={idx}
                        className="rounded-xl bg-white/8 border border-white/15 p-3.5 flex flex-col justify-between gap-2.5"
                      >
                        <div className="space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            <span className="text-[11px] font-mono font-bold text-[#A8D5BA]">
                              S0{idx + 1} · {beat.timestamp}
                            </span>
                            <div className="flex items-center gap-1">
                              <span className={`text-[9px] font-bold uppercase px-2 py-0.5 rounded-full border ${prodBadge.cls}`}>
                                {prodBadge.label}
                                {beat.origin_confidence === "observed" ? "" : "~"}
                              </span>
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                                {beat.product_frame_pct}%
                              </span>
                            </div>
                          </div>

                          <div className="text-xs font-bold text-white">{beat.phase}</div>
                          <p className="text-[11px] text-[#D4E3DA] leading-relaxed">
                            {beat.visual_action}
                          </p>

                          {/* Camera, Lighting, Color & Cut Forensics */}
                          {(beat.camera_spec || beat.lighting_setup) && (
                            <div className="rounded-lg bg-black/30 border border-white/10 p-2 space-y-1 text-[10px] text-[#CBE0D2]">
                              {beat.camera_spec && (
                                <div className="flex items-start gap-1.5">
                                  <Camera className="w-3 h-3 text-[#A8D5BA] shrink-0 mt-0.5" />
                                  <span>{beat.camera_spec}</span>
                                </div>
                              )}
                              {beat.lighting_setup && (
                                <div className="flex items-start gap-1.5">
                                  <Sun className="w-3 h-3 text-amber-300 shrink-0 mt-0.5" />
                                  <span>
                                    {beat.lighting_setup}
                                    {beat.transition ? ` · Cut: ${beat.transition}` : ""}
                                  </span>
                                </div>
                              )}
                            </div>
                          )}

                          {/* Per-Shot Remake Blueprint (Shooting Plan / AI Prompt / Remotion Spec) */}
                          {beat.remake_blueprint && (
                            <div className="rounded-lg bg-[#063B23]/80 border border-[#137A4B]/70 p-2.5 space-y-1">
                              <div className="flex items-center justify-between gap-1">
                                <span className="text-[10px] font-bold uppercase tracking-wider text-[#A8D5BA]">
                                  Remake: {remakeTitle}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => handleCopyText(copyId, beat.remake_blueprint || "")}
                                  className="inline-flex items-center gap-1 text-[9px] font-semibold px-1.5 py-0.5 rounded bg-white/10 hover:bg-white/20 text-white cursor-pointer"
                                >
                                  {copiedKey === copyId ? (
                                    <Check className="w-2.5 h-2.5 text-emerald-300" />
                                  ) : (
                                    <Copy className="w-2.5 h-2.5" />
                                  )}
                                  {copiedKey === copyId ? "Copied" : "Copy"}
                                </button>
                              </div>
                              <p className="text-[10px] text-[#E1EFE6] leading-snug">
                                {beat.remake_blueprint}
                              </p>
                            </div>
                          )}
                        </div>

                        <div className="pt-2 border-t border-white/10 text-[10px] text-[#A8D5BA] font-medium">
                          {beat.caption_or_audio}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* 3-Slot SP Multi-Video Replication Plan */}
                <div className="pt-2 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[#A8D5BA]">
                      Recommended 3-Slot Video Generation Plan (Amazon 1-Feature-Per-Video Best Practice)
                    </h4>
                    <span className="text-[10px] text-[#C8DDD0]">
                      Push directly to video AI model to generate these 3 silent feature clips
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

              {/* Recommended Improvements */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                <div className="lg:col-span-5 bg-white rounded-xl border border-[#D8E0D8] p-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[#063B23] mb-2.5 flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5 text-[#0A5C36]" />
                    Why This Creative Works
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
                    AI Recommendations to Improve This Video
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    {analysis.improvement_opportunities.map((opp, idx) => (
                      <div key={idx} className="bg-white rounded-xl border border-[#D4E3D9] p-3">
                        <div className="text-xs font-bold text-[#063B23]">{opp.area}</div>
                        <div className="text-[11px] text-rose-800/90 mt-1">
                          <strong>Gap:</strong> {opp.gap}
                        </div>
                        <div className="text-[11px] text-[#2B3932] mt-1 leading-snug">
                          <strong>Fix:</strong> {opp.action}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* INTERACTIVE TALK TO THIS SPONSORED AD + ASSET LIBRARY MATCHING */}
              <div className="bg-white rounded-2xl border-2 border-[#0A5C36]/30 p-5 space-y-3.5 shadow-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 rounded-lg bg-[#0A5C36] text-white flex items-center justify-center shrink-0">
                      <MessageSquare className="w-4 h-4" />
                    </div>
                    <div>
                      <h3 className="text-xs font-bold uppercase tracking-wider text-[#063B23]">
                        Talk to This Sponsored Ad &amp; Re-Engineer with Your Asset Library
                      </h3>
                      <p className="text-[11px] text-[#55665D]">
                        Ask how to beat {ad.brand_name} using your uploaded brand photos &amp; videos, then push 1-click to AI Studio.
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-full bg-[#EDF5F0] text-[#063B23]">
                    <FolderOpen className="w-3.5 h-3.5 text-[#0A5C36]" />
                    {assets.length} Brand Assets Connected
                  </span>
                </div>

                {/* Quick Prompt Chips */}
                <div className="flex flex-wrap gap-1.5">
                  {[
                    "Which of our uploaded brand assets should we pair to beat this ad?",
                    "How should we re-engineer this into a Sponsored Brand banner for an SB v4 split test?",
                    "Turn this into 3 silent Sponsored Products feature videos using our assets",
                  ].map((promptText, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => handleChatWithAd(promptText)}
                      disabled={chatLoading}
                      className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-[#F1F6F3] hover:bg-[#0A5C36] hover:text-white text-[#063B23] border border-[#CFE0D4] transition-colors cursor-pointer disabled:opacity-60"
                    >
                      {promptText}
                    </button>
                  ))}
                </div>

                {/* Chat Input */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleChatWithAd();
                  }}
                  className="flex items-center gap-2"
                >
                  <input
                    value={chatQuestion}
                    onChange={(e) => setChatQuestion(e.target.value)}
                    placeholder={`Ask about ${ad.brand_name}'s creative hook, your Asset Library matches, or what to test next...`}
                    className="flex-1 min-w-0 rounded-xl border border-[#CFD8D0] bg-[#FAFBF9] px-3.5 py-2 text-xs text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                  />
                  <button
                    type="submit"
                    disabled={chatLoading}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60 shrink-0"
                  >
                    {chatLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                    Ask Ad
                  </button>
                </form>

                {/* Conversational Reply + Matched Brand Assets + 1-Click Re-Engineer Button */}
                {chatReply && (
                  <div className="rounded-xl bg-[#F4F8F5] border border-[#C6DDCE] p-4 space-y-3">
                    <p className="text-xs text-[#1C2421] leading-relaxed">{chatReply.answer}</p>

                    {chatReply.matched_assets.length > 0 && (
                      <div className="space-y-1.5">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#063B23]">
                          Matched Assets from Your Asset Library
                        </div>
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                          {chatReply.matched_assets.map((m) => (
                            <div
                              key={m.asset_id}
                              className="flex items-center gap-2.5 rounded-lg bg-white border border-[#DCE6DF] p-2 min-w-0"
                            >
                              <img
                                src={resolveMediaUrl(m.file_url)}
                                alt={m.title}
                                className="w-10 h-10 rounded object-cover border border-[#E5EBE5] shrink-0"
                              />
                              <div className="min-w-0">
                                <div className="text-[11px] font-bold text-[#1C2421] truncate">{m.title}</div>
                                <div className="text-[10px] text-[#55665D] line-clamp-2">{m.why_use}</div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#D7E6DC]">
                      <span className="text-[11px] text-[#3B4E44]">
                        Recommended Format: <strong>{chatReply.recommended_format}</strong>
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          const fmt =
                            chatReply.recommended_format === "Sponsored Brands Video" ||
                            chatReply.recommended_format === "Sponsored Products Video"
                              ? chatReply.recommended_format
                              : "Sponsored Brand";
                          onGenerateUpgrade(
                            ad,
                            chatReply.reengineer_brief,
                            fmt,
                            chatReply.matched_assets.map((a) => a.asset_id)
                          );
                          onClose();
                        }}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#063B23] hover:bg-[#0A5C36] text-white text-xs font-bold cursor-pointer shadow-xs"
                      >
                        <Wand2 className="w-3.5 h-3.5" />
                        Re-Engineer Creative ({chatReply.recommended_format})
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Sticky Video Generation Handoff Footer with Transparent Credits */}
        {analysis && (
          <div className="px-6 py-4 bg-white border-t border-[#DCE3DC] flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-[#54645C]">
              Push these improvements to our <strong>Video Generation Model</strong> to produce new clips:
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => {
                  onGenerateUpgrade(ad, analysis.sp_video_brief, "Sponsored Products Video");
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#1C2421] hover:bg-[#063B23] text-[#F8F6F0] text-xs font-bold cursor-pointer transition-colors"
              >
                <Film className="w-3.5 h-3.5" />
                Generate SP Video (50 Credits)
              </button>
              <button
                onClick={() => {
                  onGenerateUpgrade(
                    ad,
                    `Reverse-engineer ${ad.brand_name}'s video on '${ad.search_keyword}' using our video database benchmark: 15-second Sponsored Brands Video (16:9 muted autoplay, 0-3s visual proof hook, upper-safe-zone captions, >=60% product frame, zero letterboxing).`,
                    "Sponsored Brands Video"
                  );
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#137A4B] hover:bg-[#0A5C36] text-white text-xs font-bold cursor-pointer transition-colors"
              >
                <Clapperboard className="w-3.5 h-3.5" />
                Generate 15s SB Video (75 Credits)
              </button>
              <button
                onClick={() => {
                  onGenerateUpgrade(ad, analysis.sb_upgrade_brief, "Sponsored Brand");
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer transition-colors"
              >
                <Wand2 className="w-3.5 h-3.5" />
                Generate SB Banner (25 Credits)
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
