"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Camera,
  Check,
  CheckCircle2,
  Clapperboard,
  Copy,
  Database,
  FileCode2,
  Film,
  FolderKanban,
  Lightbulb,
  Loader2,
  MessageSquare,
  Play,
  Plus,
  Rocket,
  Search,
  Send,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
  UploadCloud,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type {
  BrandAsset,
  CampaignProjectDetail,
  CampaignProjectSummary,
  CorpusFlywheel,
  ScrapedAd,
} from "@/lib/types";

interface ProjectsHubPanelProps {
  projects: CampaignProjectSummary[];
  allAssets: BrandAsset[];
  activeProjectId: string | null;
  onSelectProject: (projectId: string | null) => void;
  onInspectAd: (ad: ScrapedAd) => void;
  onRefreshAll: () => Promise<void>;
}

const STAGES = [
  { num: 1, label: "1. Goal & Talk-Through" },
  { num: 2, label: "2. Competitors" },
  { num: 3, label: "3. Asset Check" },
  { num: 4, label: "4. Video Hypothesis" },
  { num: 5, label: "5. Approve" },
  { num: 6, label: "6. Ready to Launch" },
];

const GOAL_PRESETS = [
  "Beat Top SB Video & Launch 3 SP Feature Videos",
  "Lift Top-of-Search CTR with SB v4 Custom Lifestyle Split Test",
  "Fix Mismatched Keyword Cluster with Targeted Creative",
  "New Product Launch — Full SB + SP Multi-Video Package",
];

export function ProjectsHubPanel({
  projects,
  allAssets,
  activeProjectId,
  onSelectProject,
  onInspectAd,
  onRefreshAll,
}: ProjectsHubPanelProps) {
  const [detail, setDetail] = useState<CampaignProjectDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [activeStage, setActiveStage] = useState<number>(1);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create Project form
  const [showNewForm, setShowNewForm] = useState(false);
  const [newBrand, setNewBrand] = useState("");
  const [newProduct, setNewProduct] = useState("");
  const [newAsin, setNewAsin] = useState("");
  const [newGoal, setNewGoal] = useState(GOAL_PRESETS[0]);
  const [creating, setCreating] = useState(false);

  // Stage 1 chat
  const [chatInput, setChatInput] = useState("");
  const [sendingChat, setSendingChat] = useState(false);

  // Stage 2 live scan
  const [scanning, setScanning] = useState(false);

  // Stage 3 upload
  const [uploadingAsset, setUploadingAsset] = useState(false);

  // Stage 4 submit hypothesis
  const [submittingHyp, setSubmittingHyp] = useState(false);
  const [showMd, setShowMd] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // Stage 6 launch
  const [launching, setLaunching] = useState(false);

  // SQL Creative Vault & $100 vs $1,000 Corpus Flywheel
  const [flywheel, setFlywheel] = useState<CorpusFlywheel | null>(null);
  const [showScaleModel, setShowScaleModel] = useState(false);

  useEffect(() => {
    api
      .getCorpusFlywheel()
      .then(setFlywheel)
      .catch(() => setFlywheel(null));
  }, [projects.length]);

  const loadDetail = useCallback(async (pid: string, syncStage = true) => {
    setLoadingDetail(true);
    setError(null);
    try {
      const data = await api.getProject(pid);
      setDetail(data);
      if (syncStage) {
        setActiveStage(data.project.current_stage || 1);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load project");
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  useEffect(() => {
    if (activeProjectId) {
      loadDetail(activeProjectId, true);
      setNotice(null);
    } else {
      setDetail(null);
    }
  }, [activeProjectId, loadDetail]);

  async function handleCreateProject(e: React.FormEvent) {
    e.preventDefault();
    if (!newBrand.trim() || !newProduct.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const created = await api.createProject({
        brand_name: newBrand.trim(),
        product_name: newProduct.trim(),
        asin: newAsin.trim() || undefined,
        goal: newGoal.trim() || GOAL_PRESETS[0],
        marketplace: "US",
      });
      await onRefreshAll();
      setShowNewForm(false);
      setNewBrand("");
      setNewProduct("");
      setNewAsin("");
      onSelectProject(created.project.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setCreating(false);
    }
  }

  async function handleSendChat(e: React.FormEvent) {
    e.preventDefault();
    if (!detail || !chatInput.trim()) return;
    setSendingChat(true);
    setError(null);
    try {
      const updated = await api.chatProjectBrief(detail.project.id, chatInput.trim());
      setDetail(updated);
      setChatInput("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setSendingChat(false);
    }
  }

  async function handleGoStage(stage: number) {
    setActiveStage(stage);
    if (!detail) return;
    try {
      const updated = await api.updateProjectStage(detail.project.id, { current_stage: stage });
      setDetail(updated);
      await onRefreshAll();
    } catch {
      // keep local stage even if background save fails
    }
  }

  async function handleScanCompetitors() {
    if (!detail) return;
    setScanning(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.scanProjectCompetitors(detail.project.id);
      setDetail(updated);
      await onRefreshAll();
      setNotice(`Live Amazon SERP scanned for '${detail.project.keywords[0] || detail.project.product_name}'.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Live scan failed");
    } finally {
      setScanning(false);
    }
  }

  async function handleUploadProjectAsset(file: File, assetType: string) {
    if (!detail) return;
    setUploadingAsset(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("title", `${detail.project.brand_name} — ${file.name}`);
      form.append("brand_name", detail.project.brand_name);
      form.append("asset_type", assetType);
      form.append("tags", `${detail.project.brand_name.toLowerCase()},project`);
      const uploaded = await api.uploadAsset(form);
      const nextIds = Array.from(new Set([...detail.matched_assets.map((a) => a.id), uploaded.id]));
      const updated = await api.updateProjectStage(detail.project.id, { asset_ids: nextIds });
      setDetail(updated);
      await onRefreshAll();
      setNotice(`Uploaded '${uploaded.title}' directly into ${detail.project.name}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploadingAsset(false);
    }
  }

  async function handleToggleExistingAsset(assetId: string) {
    if (!detail) return;
    const current = new Set(detail.matched_assets.map((a) => a.id));
    if (current.has(assetId)) current.delete(assetId);
    else current.add(assetId);
    const updated = await api.updateProjectStage(detail.project.id, {
      asset_ids: Array.from(current),
    });
    setDetail(updated);
    await onRefreshAll();
  }

  async function handleSubmitHypothesis(
    adType: "Sponsored Brands Video" | "Sponsored Products Video" | "Sponsored Brand"
  ) {
    if (!detail) return;
    setSubmittingHyp(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.submitProjectHypothesis(detail.project.id, {
        ad_type: adType,
        num_variants: 2,
      });
      setDetail(updated);
      setActiveStage(5);
      await onRefreshAll();
      setNotice(`Produced 2 ${adType} variants for ${detail.project.name} — ready for approval!`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit hypothesis");
    } finally {
      setSubmittingHyp(false);
    }
  }

  async function handleDecision(creativeId: string, decision: "approved" | "not_approved") {
    if (!detail) return;
    try {
      await api.updateCreativeStatus(creativeId, {
        approval_status: decision,
        reviewer_name: `${detail.project.brand_name} Lead`,
      });
      await loadDetail(detail.project.id, false);
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update approval status");
    }
  }

  async function handleLaunchProject() {
    if (!detail) return;
    setLaunching(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.launchProject(detail.project.id);
      setNotice(`${res.message} (Jobs: ${res.push_job_ids.join(", ")})`);
      await loadDetail(detail.project.id, false);
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Launch failed");
    } finally {
      setLaunching(false);
    }
  }

  async function copyText(key: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(key);
      setTimeout(() => setCopiedId(null), 1600);
    } catch {
      // ignore
    }
  }

  // ---------- VIEW A: PROJECTS HUB (CLEAN CARDS FOR EVERY BRAND + PRODUCT) ----------
  if (!activeProjectId) {
    return (
      <div className="space-y-5">
        <div className="bg-[#063B23] text-[#F8F6F0] rounded-2xl p-6 flex flex-wrap items-center justify-between gap-4 shadow-sm">
          <div>
            <div className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white">
              <Rocket className="w-3 h-3" /> Project-Ready Architecture
            </div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide mt-1.5">
              Projects Hub — One Goal-Driven Workspace Per Brand &amp; Product
            </h2>
            <p className="text-xs text-[#C8DDD0] mt-1 max-w-2xl">
              Every project carries your Brand, Product &amp; Campaign Goal cleanly through 6 stages:
              <strong> Goal &amp; Talk-Through → Competitor Intel → Asset Check → Video Hypothesis → Approve → Ready to Launch</strong>.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowNewForm((v) => !v)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#F8F6F0] hover:bg-white text-[#063B23] text-xs font-bold cursor-pointer shadow-sm"
          >
            <Plus className="w-4 h-4" />
            New Brand Project
          </button>
        </div>

        {/* Compounding SQL Creative Vault & $100 vs $1,000 Intelligence Model */}
        {flywheel && (
          <div className="bg-white rounded-2xl border border-[#CFE0D4] p-4 space-y-3 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-bold px-2.5 py-1 rounded-full bg-[#063B23] text-[#A8D5BA]">
                  <Database className="w-3.5 h-3.5" />
                  {flywheel.storage_engine}
                </span>
                <span className="text-xs font-bold text-[#1C2421]">
                  {flywheel.total_creatives_stored.toLocaleString()} Creatives Stored Forever
                </span>
                <span className="text-xs text-[#0A5C36] font-semibold">
                  · {flywheel.playable_video_mp4s} Playable SBV MP4s
                </span>
                <span className="text-xs text-[#54645C]">
                  · {flywheel.total_ad_sightings.toLocaleString()} Longitudinal Sightings across {flywheel.unique_brands_indexed} Brands
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowScaleModel((v) => !v)}
                className="text-xs font-bold px-3 py-1.5 rounded-xl bg-[#EDF5F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] transition-colors cursor-pointer"
              >
                {showScaleModel ? "Hide $100 vs $1,000 Corpus & Training Model" : "View $100 vs $1,000 Corpus & Good/Bad Ad Model"}
              </button>
            </div>

            {showScaleModel && (
              <div className="pt-3 border-t border-[#E6ECE6] space-y-4">
                <div className="rounded-xl bg-[#EDF5F0] border border-[#C6DDCE] p-3.5 text-xs text-[#1C2421] leading-relaxed">
                  <strong className="text-[#063B23]">Why $1,000 Marginally Beats $100 (Supervised Winner Labeling): </strong>
                  {flywheel.why_1000_beats_100_summary}
                </div>

                {/* Scale Projections Table ($100 vs $1,000) */}
                <div className="overflow-x-auto rounded-xl border border-[#DCE3DC]">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-[#F4F7F5] border-b border-[#DCE3DC] text-[#063B23]">
                        <th className="py-2 px-3">Scrape Budget</th>
                        <th className="py-2 px-3">Total Ads</th>
                        <th className="py-2 px-3">Playable SB Videos</th>
                        <th className="py-2 px-3">SB Banners</th>
                        <th className="py-2 px-3">SP Product Cards</th>
                        <th className="py-2 px-3">Keywords (2 Pages)</th>
                        <th className="py-2 px-3">Intelligence Unlock</th>
                      </tr>
                    </thead>
                    <tbody>
                      {flywheel.scale_projections.map((tier, idx) => (
                        <tr key={idx} className="border-b border-[#EDF2EE]">
                          <td className="py-2.5 px-3 font-bold text-[#063B23]">
                            ${tier.budget_usd.toLocaleString()}
                            <div className="text-[10px] font-normal text-[#54645C]">{tier.actor_mode}</div>
                          </td>
                          <td className="py-2.5 px-3 font-bold">{tier.total_sponsored_ads.toLocaleString()}</td>
                          <td className="py-2.5 px-3 font-bold text-[#0A5C36]">
                            ~{tier.estimated_sb_videos_mp4.toLocaleString()}
                            <div className="text-[10px] font-normal text-[#54645C]">
                              (~{tier.estimated_unique_sb_videos.toLocaleString()} unique MP4s)
                            </div>
                          </td>
                          <td className="py-2.5 px-3">~{tier.estimated_sb_banners.toLocaleString()}</td>
                          <td className="py-2.5 px-3">~{tier.estimated_sp_product_ads.toLocaleString()}</td>
                          <td className="py-2.5 px-3 font-mono">{tier.keywords_covered_2pages.toLocaleString()}</td>
                          <td className="py-2.5 px-3 text-[11px] text-[#2D3D35] max-w-xs">{tier.intelligence_unlock}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* 4-Signal Good vs Bad Ad Labeling Framework */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {flywheel.good_vs_bad_signals.map((sig, idx) => (
                    <div key={idx} className="rounded-xl bg-[#FAFBF9] border border-[#DCE3DC] p-3 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-[#063B23]">{sig.signal_name}</span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                          {sig.weight_pct}% Weight
                        </span>
                      </div>
                      <p className="text-[11px] text-[#4C5E55]">{sig.how_measured}</p>
                      <p className="text-[11px] text-[#0A5C36]">
                        <strong>Good (Winner):</strong> {sig.good_winner_threshold}
                      </p>
                      <p className="text-[11px] text-rose-800">
                        <strong>Bad (Loser):</strong> {sig.bad_loser_threshold}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* New Project Creator */}
        {showNewForm && (
          <form
            onSubmit={handleCreateProject}
            className="bg-white rounded-2xl border-2 border-[#0A5C36]/40 p-5 space-y-4 shadow-sm"
          >
            <h3 className="text-sm font-bold text-[#063B23]">Start a New Brand &amp; Product Project</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-[10px] font-bold uppercase text-[#4F6057] mb-1">
                  Brand Name *
                </label>
                <input
                  required
                  value={newBrand}
                  onChange={(e) => setNewBrand(e.target.value)}
                  placeholder="e.g. Nike, Moodclue"
                  className="w-full rounded-xl border border-[#CFD8D0] px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="block text-[10px] font-bold uppercase text-[#4F6057] mb-1">
                  Product Name *
                </label>
                <input
                  required
                  value={newProduct}
                  onChange={(e) => setNewProduct(e.target.value)}
                  placeholder="e.g. Running Shoes, Gracie West Dish Cloth"
                  className="w-full rounded-xl border border-[#CFD8D0] px-3 py-2 text-xs"
                />
              </div>
              <div>
                <label className="block text-[10px] font-bold uppercase text-[#4F6057] mb-1">
                  ASIN (Optional)
                </label>
                <input
                  value={newAsin}
                  onChange={(e) => setNewAsin(e.target.value)}
                  placeholder="B0..."
                  className="w-full rounded-xl border border-[#CFD8D0] px-3 py-2 text-xs font-mono"
                />
              </div>
            </div>
            <div>
              <label className="block text-[10px] font-bold uppercase text-[#4F6057] mb-1">
                Defined Campaign Goal
              </label>
              <input
                value={newGoal}
                onChange={(e) => setNewGoal(e.target.value)}
                className="w-full rounded-xl border border-[#CFD8D0] px-3 py-2 text-xs"
              />
              <div className="flex flex-wrap gap-1.5 mt-2">
                {GOAL_PRESETS.map((g) => (
                  <button
                    key={g}
                    type="button"
                    onClick={() => setNewGoal(g)}
                    className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-[#EDF5F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] cursor-pointer"
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowNewForm(false)}
                className="px-3.5 py-2 rounded-xl border border-[#CFD8D0] text-xs font-semibold text-[#4F6057] cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creating}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
              >
                {creating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Rocket className="w-3.5 h-3.5" />}
                Create &amp; Open Project
              </button>
            </div>
          </form>
        )}

        {error && (
          <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-900">
            {error}
          </div>
        )}

        {/* Project Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {projects.map((p) => {
            const stageMeta = STAGES.find((s) => s.num === p.current_stage) || STAGES[0];
            return (
              <div
                key={p.id}
                onClick={() => onSelectProject(p.id)}
                className="bg-white rounded-2xl border border-[#D4DFD7] hover:border-[#0A5C36] hover:shadow-md p-5 flex flex-col justify-between gap-4 cursor-pointer transition-all"
              >
                <div className="space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[10px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#EDF5F0] text-[#063B23]">
                      Stage {p.current_stage}/6 · {stageMeta.label.replace(/^\d+\.\s*/, "")}
                    </span>
                    {p.asin && (
                      <span className="text-[10px] font-mono text-[#5B6B63]">{p.asin}</span>
                    )}
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-[#1C2421] leading-snug">{p.name}</h3>
                    <p className="text-xs text-[#0A5C36] font-semibold mt-1">{p.goal}</p>
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {p.keywords.slice(0, 3).map((kw) => (
                      <span
                        key={kw}
                        className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#F4F7F5] border border-[#E1E9E2] text-[#3B4E44]"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Progress Bar + Stats */}
                <div className="space-y-2.5 pt-3 border-t border-[#EDF2EE]">
                  <div className="w-full h-1.5 rounded-full bg-[#E8EFEA] overflow-hidden">
                    <div
                      className="h-full bg-[#0A5C36]"
                      style={{ width: `${Math.round((p.current_stage / 6) * 100)}%` }}
                    />
                  </div>
                  <div className="grid grid-cols-4 gap-1 text-center text-[10px]">
                    <div className="rounded-lg bg-[#F8FAF8] py-1.5">
                      <div className="font-bold text-xs text-[#1C2421]">{p.competitor_count}</div>
                      <div className="text-[#5B6B63]">Ads</div>
                    </div>
                    <div className="rounded-lg bg-[#F8FAF8] py-1.5">
                      <div className="font-bold text-xs text-[#0A5C36]">{p.video_count}</div>
                      <div className="text-[#5B6B63]">Videos</div>
                    </div>
                    <div className="rounded-lg bg-[#F8FAF8] py-1.5">
                      <div className="font-bold text-xs text-[#1C2421]">{p.asset_count}</div>
                      <div className="text-[#5B6B63]">Assets</div>
                    </div>
                    <div className="rounded-lg bg-[#F8FAF8] py-1.5">
                      <div className="font-bold text-xs text-[#063B23]">{p.approved_count}/{p.creative_count}</div>
                      <div className="text-[#5B6B63]">Approved</div>
                    </div>
                  </div>
                  <div className="flex items-center justify-end text-xs font-bold text-[#0A5C36]">
                    Open Project Workspace <ArrowRight className="w-3.5 h-3.5 ml-1" />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  // ---------- VIEW B: DEDICATED 6-STAGE PROJECT WORKSPACE ----------
  if (loadingDetail || !detail) {
    return (
      <div className="bg-white rounded-2xl border border-[#DCE3DC] p-10 flex items-center justify-center gap-2 text-sm text-[#4F6057]">
        <Loader2 className="w-5 h-5 animate-spin text-[#0A5C36]" />
        Loading project workspace...
      </div>
    );
  }

  const p = detail.project;

  return (
    <div className="space-y-4">
      {/* Project Header + 6-Stage Stepper */}
      <div className="bg-[#063B23] text-[#F8F6F0] rounded-2xl p-5 space-y-4 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <button
              type="button"
              onClick={() => onSelectProject(null)}
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#A8D5BA] hover:text-white cursor-pointer mb-1.5"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> All Projects
            </button>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide leading-tight">
              {p.name}
            </h2>
            <p className="text-xs text-[#CBE0D2] mt-0.5">
              <strong>Goal:</strong> {p.goal} · Target SB v4 Campaign:{" "}
              <span className="font-mono">{p.campaign_id}</span>
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded-full bg-white/10 font-mono">
              {p.competitor_count} Ads ({p.video_count} Videos)
            </span>
            <span className="px-2.5 py-1 rounded-full bg-[#137A4B] font-bold">
              {p.approved_count}/{p.creative_count} Approved
            </span>
          </div>
        </div>

        {/* 6-Stage Stepper Bar */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
          {STAGES.map((st) => {
            const isCurrent = activeStage === st.num;
            const isPast = p.current_stage > st.num;
            return (
              <button
                key={st.num}
                type="button"
                onClick={() => handleGoStage(st.num)}
                className={`px-3 py-2 rounded-xl text-left text-xs font-bold transition-all cursor-pointer border ${
                  isCurrent
                    ? "bg-[#F8F6F0] text-[#063B23] border-white shadow-sm"
                    : isPast
                    ? "bg-[#137A4B]/80 text-white border-[#137A4B]"
                    : "bg-white/8 text-[#CBE0D2] border-white/15 hover:bg-white/15"
                }`}
              >
                {st.label}
              </button>
            );
          })}
        </div>
      </div>

      {notice && (
        <div className="rounded-xl bg-[#EDF5F0] border border-[#0A5C36] px-4 py-2.5 text-xs font-semibold text-[#063B23] flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-[#0A5C36] shrink-0" />
          <span>{notice}</span>
        </div>
      )}
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs text-rose-900">
          {error}
        </div>
      )}

      {/* STAGE 1: GOAL & TALK-THROUGH */}
      {activeStage === 1 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2EE] pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#063B23] flex items-center gap-1.5">
                <MessageSquare className="w-4 h-4 text-[#0A5C36]" />
                Stage 1 · Define Goal &amp; Talk Through Your Product Angle
              </h3>
              <p className="text-xs text-[#54645C] mt-0.5">
                Refine your differentiators and target keywords here — every downstream stage inherits this locked brief automatically.
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleGoStage(2)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
            >
              Next: Competitor Intel <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {p.keywords.map((kw) => (
              <span
                key={kw}
                className="text-xs font-mono px-2.5 py-1 rounded-full bg-[#EDF5F0] border border-[#C6DDCE] text-[#063B23]"
              >
                {kw}
              </span>
            ))}
          </div>

          <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
            {detail.chat_history.map((turn, idx) => (
              <div
                key={idx}
                className={`rounded-xl p-3.5 text-xs leading-relaxed ${
                  turn.role === "user"
                    ? "bg-[#063B23] text-[#F8F6F0] ml-8"
                    : "bg-[#F4F7F5] border border-[#DCE6DF] text-[#1C2421] mr-8"
                }`}
              >
                <div className="text-[10px] font-bold uppercase opacity-75 mb-1">
                  {turn.role === "user" ? `${p.brand_name} Team` : "AdFlight Project Strategist"}
                </div>
                {turn.text}
              </div>
            ))}
          </div>

          <form onSubmit={handleSendChat} className="flex items-center gap-2">
            <input
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder={`Talk through ${p.product_name}'s #1 proof point, buyer objection, or target audience...`}
              className="flex-1 rounded-xl border border-[#CFD8D0] bg-[#FAFBF9] px-3.5 py-2.5 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />
            <button
              type="submit"
              disabled={sendingChat || !chatInput.trim()}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
            >
              {sendingChat ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
              Lock into Brief
            </button>
          </form>
        </section>
      )}

      {/* STAGE 2: PROJECT-SCOPED COMPETITOR INTEL */}
      {activeStage === 2 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2EE] pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#063B23]">
                Stage 2 · Competitor Ads &amp; Live Videos for {p.name} ({detail.competitor_ads.length})
              </h3>
              <p className="text-xs text-[#54645C]">
                Strictly filtered to this project&apos;s keywords — click any card to watch its MP4 &amp; inspect shot-by-shot `VIDEO.md` forensics.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleScanCompetitors}
                disabled={scanning}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[#0A5C36] text-[#063B23] hover:bg-[#EDF5F0] text-xs font-bold cursor-pointer disabled:opacity-60"
              >
                {scanning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                {scanning ? "Scanning 25–30 Live Ads..." : "Pull 25–30 Live Competitor Ads"}
              </button>
              <button
                type="button"
                onClick={() => handleGoStage(3)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
              >
                Next: Asset Check <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {detail.competitor_ads.length === 0 ? (
            <div className="rounded-xl bg-[#F8FAF8] border border-[#DCE3DC] p-6 text-center text-xs text-[#54645C]">
              No ads scraped for this project&apos;s keywords yet. Click <strong>Pull Fresh Live SERP</strong> above to fetch live Amazon Sponsored Brands &amp; Videos.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3.5">
              {detail.competitor_ads.map((ad) => (
                <div
                  key={ad.id}
                  onClick={() => onInspectAd(ad)}
                  className="rounded-xl border border-[#DCE3DC] hover:border-[#0A5C36] bg-[#FAFBF9] p-3 flex flex-col justify-between gap-2 cursor-pointer transition-colors"
                >
                  <div className="space-y-2">
                    <div className="relative aspect-[16/10] rounded-lg overflow-hidden bg-[#1C2421]">
                      <img
                        src={resolveMediaUrl(ad.image_url)}
                        alt={ad.headline}
                        className="w-full h-full object-cover"
                      />
                      {ad.video_url && (
                        <span className="absolute top-1.5 left-1.5 inline-flex items-center gap-1 text-[9px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                          <Play className="w-2.5 h-2.5 fill-current" /> Playable SBV MP4
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-bold text-[#063B23]">{ad.brand_name}</span>
                      <span className="px-1.5 py-0.5 rounded bg-[#EDF5F0] text-[#063B23] font-semibold">
                        {ad.ad_type}
                      </span>
                    </div>
                    <div className="text-xs font-bold text-[#1C2421] line-clamp-2">{ad.headline}</div>
                  </div>
                  <div className="pt-2 border-t border-[#E6ECE6] flex items-center justify-between text-[10px] text-[#4F6057]">
                    <span className="font-mono">{ad.asin || ad.search_keyword}</span>
                    <span className="font-bold text-[#0A5C36]">Inspect VIDEO.md →</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* STAGE 3: ASSET LIBRARY CHECK & MISSING SHOT GAPS */}
      {activeStage === 3 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2EE] pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#063B23] flex items-center gap-1.5">
                <FolderKanban className="w-4 h-4 text-[#0A5C36]" />
                Stage 3 · Asset Library Audit &amp; Missing Shot Gaps
              </h3>
              <p className="text-xs text-[#54645C]">
                Checks which brand photos/clips you already have for {p.name} and flags any missing shots before spending video credits.
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleGoStage(4)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
            >
              Next: Video Hypothesis <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* 3-Shot Gap Checklist */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {detail.asset_gaps.map((gap, i) => (
              <div
                key={i}
                className={`rounded-xl border p-3.5 space-y-1.5 ${
                  gap.status === "matched"
                    ? "bg-[#EDF5F0] border-[#BBD6C4]"
                    : "bg-amber-50/70 border-amber-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[#1C2421]">{gap.shot_phase}</span>
                  {gap.status === "matched" ? (
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                      Matched
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-600 text-white">
                      <AlertTriangle className="w-3 h-3" /> Gap
                    </span>
                  )}
                </div>
                <p className="text-[11px] text-[#35463E]">{gap.detail}</p>
                <p className="text-[11px] font-semibold text-[#063B23] pt-1 border-t border-black/10">
                  {gap.recommended_action}
                </p>
              </div>
            ))}
          </div>

          {/* Direct Project Uploader + Link Existing Assets */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 pt-2">
            <div className="lg:col-span-5 rounded-xl bg-[#FAFBF9] border border-dashed border-[#0A5C36]/50 p-4 space-y-2.5">
              <div className="text-xs font-bold text-[#063B23] flex items-center gap-1.5">
                <UploadCloud className="w-4 h-4 text-[#0A5C36]" />
                Upload Raw Product Photo or Video Clip into {p.brand_name}
              </div>
              <p className="text-[11px] text-[#54645C]">
                Drop raw client footage (MP4/MOV) or product hero photos — automatically attached to this project.
              </p>
              <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer">
                {uploadingAsset ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <UploadCloud className="w-3.5 h-3.5" />}
                {uploadingAsset ? "Uploading..." : "Choose File to Upload"}
                <input
                  type="file"
                  accept="image/*,video/*"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) {
                      const type = f.type.startsWith("video/") ? "Video" : "Product Photo";
                      handleUploadProjectAsset(f, type);
                    }
                  }}
                />
              </label>
            </div>

            <div className="lg:col-span-7 space-y-2">
              <div className="text-xs font-bold text-[#063B23]">
                Project-Linked Brand Assets ({detail.matched_assets.length}) — Click to Attach / Detach
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {allAssets.map((a) => {
                  const linked = detail.matched_assets.some((m) => m.id === a.id);
                  return (
                    <button
                      key={a.id}
                      type="button"
                      onClick={() => handleToggleExistingAsset(a.id)}
                      className={`flex items-center gap-2.5 rounded-xl p-2 text-left border cursor-pointer transition-colors ${
                        linked
                          ? "bg-[#EDF5F0] border-[#0A5C36]"
                          : "bg-white border-[#DCE3DC] hover:border-[#0A5C36]/50"
                      }`}
                    >
                      <img
                        src={resolveMediaUrl(a.file_url)}
                        alt={a.title}
                        className="w-11 h-11 rounded-lg object-cover shrink-0"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-bold text-[#1C2421] truncate">{a.title}</div>
                        <div className="text-[10px] text-[#54645C]">{a.asset_type}</div>
                      </div>
                      {linked && <CheckCircle2 className="w-4 h-4 text-[#0A5C36] shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* STAGE 4: VIDEO & CREATIVE HYPOTHESIS + SUBMIT TO PRODUCE */}
      {activeStage === 4 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="rounded-2xl bg-[#EDF5F0] border-2 border-[#0A5C36]/35 p-4 space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1.5 max-w-3xl">
                <div className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#0A5C36] text-white">
                  <Lightbulb className="w-3 h-3" /> Stage 4 · Video Improvement Hypothesis
                </div>
                <h3 className="text-sm font-bold text-[#063B23]">
                  {detail.playbook.improvement_hypothesis.headline}
                </h3>
                <p className="text-xs text-[#2B3D34] leading-relaxed">
                  <strong>Why Competitors Win:</strong> {detail.playbook.improvement_hypothesis.why_competitors_win}
                </p>
                <p className="text-xs text-[#063B23] leading-relaxed">
                  <strong>Our Hypothesis:</strong> {detail.playbook.improvement_hypothesis.where_we_beat_them}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => handleSubmitHypothesis("Sponsored Brands Video")}
                  disabled={submittingHyp}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                >
                  {submittingHyp ? <Loader2 className="w-4 h-4 animate-spin" /> : <Clapperboard className="w-4 h-4" />}
                  Submit &amp; Produce SB Videos
                </button>
                <button
                  type="button"
                  onClick={() => handleSubmitHypothesis("Sponsored Products Video")}
                  disabled={submittingHyp}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-[#1C2421] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                >
                  <Film className="w-4 h-4" />
                  Produce SP Feature Videos
                </button>
              </div>
            </div>
          </div>

          {/* Shot-by-Shot Remake Blueprints + Master VIDEO.md */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#063B23]">
              Reverse-Engineered Shot Blueprint ({detail.playbook.winning_production_mix})
            </h4>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setShowMd((v) => !v)}
                className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-[#1C2421] text-[#A8D5BA] cursor-pointer"
              >
                <FileCode2 className="w-3.5 h-3.5" />
                {showMd ? "Hide VIDEO.md" : `VIDEO.md (~${detail.playbook.videomd_token_estimate} tok)`}
              </button>
              <button
                type="button"
                onClick={() => copyText("proj-md", detail.playbook.master_video_md)}
                className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg border border-[#CFD8D0] text-[#063B23] cursor-pointer"
              >
                {copiedId === "proj-md" ? <Check className="w-3.5 h-3.5 text-[#0A5C36]" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedId === "proj-md" ? "Copied" : "Copy"}
              </button>
            </div>
          </div>

          {showMd && (
            <pre className="text-[11px] font-mono bg-[#1C2421] text-[#DCECE2] rounded-xl p-3.5 max-h-56 overflow-y-auto whitespace-pre-wrap">
              {detail.playbook.master_video_md}
            </pre>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {detail.playbook.master_shots.map((s) => (
              <div
                key={s.shot_number}
                className="rounded-xl bg-[#1C2421] text-[#F8F6F0] border border-[#0A5C36] p-3.5 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono font-bold text-[#A8D5BA]">
                    S0{s.shot_number} · {s.timestamp}
                  </span>
                  <span className="text-[9px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#137A4B] text-white">
                    {s.remake_method.replace("_", " ")}
                  </span>
                </div>
                <div className="text-xs font-bold">{s.phase}</div>
                <div className="flex items-start gap-1.5 text-[10px] text-[#CBE0D2]">
                  <Camera className="w-3 h-3 text-[#A8D5BA] shrink-0 mt-0.5" />
                  <span>{s.camera_spec}</span>
                </div>
                <p className="text-[11px] text-[#DCECE2] bg-black/30 rounded-lg p-2.5 border border-white/10">
                  {s.remake_blueprint}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* STAGE 5: SUBMIT & APPROVE GATE */}
      {activeStage === 5 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2EE] pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#063B23]">
                Stage 5 · Project Approval Gate ({detail.creatives.length} Variants)
              </h3>
              <p className="text-xs text-[#54645C]">
                Approve in-app or copy the shareable brand review link for Monday / Notion. Approved assets advance to Ready to Launch.
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleGoStage(6)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
            >
              Next: Ready to Launch <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {detail.creatives.length === 0 ? (
            <div className="rounded-xl bg-[#F8FAF8] border border-[#DCE3DC] p-6 text-center space-y-2">
              <p className="text-xs text-[#54645C]">
                No variants produced for {p.name} yet. Submit your hypothesis in Stage 4 to produce your batch.
              </p>
              <button
                type="button"
                onClick={() => handleGoStage(4)}
                className="px-4 py-2 rounded-xl bg-[#0A5C36] text-white text-xs font-bold cursor-pointer"
              >
                Go to Stage 4 · Submit Hypothesis
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {detail.creatives.map((c) => {
                const reviewUrl =
                  typeof window !== "undefined"
                    ? `${window.location.origin}/review/${c.share_token}`
                    : `/review/${c.share_token}`;
                const isApproved = c.approval_status === "approved" || c.approval_status === "published";
                return (
                  <div
                    key={c.id}
                    className={`rounded-xl border p-4 space-y-3 ${
                      isApproved ? "border-[#0A5C36] bg-[#F4F9F6]" : "border-[#DCE3DC] bg-white"
                    }`}
                  >
                    <div className="space-y-3">
                      {c.video_url && (
                        <div className="rounded-xl overflow-hidden aspect-video bg-black border border-[#DCE3DC]">
                          <video
                            src={resolveMediaUrl(c.video_url)}
                            poster={resolveMediaUrl(c.image_url)}
                            controls
                            muted
                            loop
                            playsInline
                            className="w-full h-full object-cover"
                          />
                        </div>
                      )}
                      <div className="flex gap-3">
                        {!c.video_url && (
                          <img
                            src={resolveMediaUrl(c.image_url)}
                            alt={c.headline}
                            className="w-20 h-20 rounded-xl object-cover border border-[#E1E8E1] shrink-0"
                          />
                        )}
                        <div className="min-w-0 flex-1 space-y-1">
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-[#0A5C36]/12 text-[#063B23]">
                              {c.ad_type} · {c.variant_label} {c.video_url ? "· ▶ MP4 VIDEO" : ""}
                            </span>
                            <span
                              className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                                isApproved
                                  ? "bg-[#0A5C36] text-white"
                                  : c.approval_status === "not_approved"
                                  ? "bg-rose-100 text-rose-900"
                                  : "bg-amber-100 text-amber-900"
                              }`}
                            >
                              {c.approval_status}
                            </span>
                          </div>
                          <div className="text-xs font-bold text-[#1C2421]">{c.headline}</div>
                          <div className="text-[11px] text-[#54645C] line-clamp-2">{c.body_copy}</div>
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#E6ECE6]">
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleDecision(c.id, "approved")}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
                        >
                          <ThumbsUp className="w-3 h-3" /> Approved
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDecision(c.id, "not_approved")}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-rose-300 text-rose-800 hover:bg-rose-50 text-xs font-bold cursor-pointer"
                        >
                          <ThumbsDown className="w-3 h-3" /> Not Approved
                        </button>
                      </div>
                      <button
                        type="button"
                        onClick={() => copyText(c.id, reviewUrl)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#CFD8D0] text-[11px] font-semibold text-[#063B23] cursor-pointer"
                      >
                        {copiedId === c.id ? <Check className="w-3 h-3 text-[#0A5C36]" /> : <Copy className="w-3 h-3" />}
                        {copiedId === c.id ? "Link Copied" : "Copy Review Link"}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* STAGE 6: READY TO LAUNCH FLIGHT PACKAGE */}
      {activeStage === 6 && (
        <section className="bg-white rounded-2xl border border-[#D8E0D8] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EDF2EE] pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#063B23] flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[#0A5C36]" />
                Stage 6 · Ready-to-Launch Amazon Flight Package
              </h3>
              <p className="text-xs text-[#54645C]">
                Pre-flight verification for <strong>{p.name}</strong> → Amazon SB v4 Campaign{" "}
                <span className="font-mono">{p.campaign_id}</span> ({p.ad_group_id}).
              </p>
            </div>
            <button
              type="button"
              onClick={handleLaunchProject}
              disabled={launching || !detail.launch_readiness.ready_to_launch}
              className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-50"
            >
              {launching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Rocket className="w-4 h-4" />}
              {launching
                ? "Launching to Amazon Ads..."
                : `Launch ${detail.launch_readiness.approved_creatives_count} Approved Asset(s) to Amazon`}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl bg-[#F8FAF8] border border-[#DCE3DC] p-4 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-[#063B23]">
                Pre-Flight Checklist
              </div>
              <ul className="space-y-2 text-xs text-[#1C2421]">
                {detail.launch_readiness.checklist.map((item, idx) => (
                  <li key={idx} className="font-medium">
                    {item}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl bg-[#1C2421] text-[#F8F6F0] p-4 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-[#A8D5BA]">
                Canonical Amazon SP Multi-Video Upload Filenames
              </div>
              <div className="space-y-1.5">
                {detail.playbook.sp_video_plan.map((slot) => (
                  <div
                    key={slot.slot_number}
                    className="text-[11px] font-mono bg-black/35 px-2.5 py-1.5 rounded border border-white/10 text-[#DCECE2]"
                  >
                    #{slot.slot_number} · {slot.canonical_filename} ({slot.duration_seconds}s · {slot.product_frame_pct}% frame)
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
