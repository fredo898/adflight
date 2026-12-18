"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Bot,
  CheckCircle2,
  GitBranch,
  Layers,
  Loader2,
  MessageSquare,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Trophy,
  UploadCloud,
  Wand2,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type {
  CreativeVariant,
  KeywordMismatchOpportunity,
  KeywordPerformance,
  SbCampaignAudit,
  SplitTest,
  SplitTestComment,
  StrategistResponse,
} from "@/lib/types";

interface SplitTestPanelProps {
  splitTests: SplitTest[];
  creatives?: CreativeVariant[];
  sbStructure?: SbCampaignAudit[];
  keywordPerformance: KeywordPerformance[];
  keywordMismatches: KeywordMismatchOpportunity[];
  onRefresh: () => Promise<void>;
  onCreateFromMismatch?: (brief: string) => void;
  compact?: boolean;
}

const ACTION_TAG_STYLES: Record<string, { label: string; cls: string }> = {
  uploaded_variant: { label: "Uploaded Variant", cls: "bg-[#0A5C36] text-white" },
  scale_winner: { label: "Scale Winner", cls: "bg-emerald-100 text-emerald-900" },
  pause_loser: { label: "Pause Loser", cls: "bg-rose-100 text-rose-900" },
  iterate: { label: "Next Iteration", cls: "bg-amber-100 text-amber-900" },
  note: { label: "Note", cls: "bg-[#EDF2EE] text-[#33463D]" },
};

export function SplitTestPanel({
  splitTests,
  creatives = [],
  sbStructure = [],
  keywordPerformance,
  keywordMismatches,
  onRefresh,
  onCreateFromMismatch,
  compact = false,
}: SplitTestPanelProps) {
  const test = splitTests[0] || null;
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [strategistReply, setStrategistReply] = useState<StrategistResponse | null>(null);

  // 1-Click Upload Creative into SB v4 Test state
  const [selectedCreativeId, setSelectedCreativeId] = useState<string>("");
  const [targetSlot, setTargetSlot] = useState<"variant_a" | "variant_b">("variant_a");
  const [uploadingCreative, setUploadingCreative] = useState(false);
  const [uploadNotice, setUploadNotice] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // In-Test Discussion Thread state
  const [comments, setComments] = useState<SplitTestComment[]>([]);
  const [commentBody, setCommentBody] = useState("");
  const [commentRole, setCommentRole] = useState<"brand" | "agency">("brand");
  const [commentTag, setCommentTag] = useState<"note" | "scale_winner" | "pause_loser" | "iterate">("note");
  const [postingComment, setPostingComment] = useState(false);

  useEffect(() => {
    if (!selectedCreativeId && creatives.length > 0) {
      setSelectedCreativeId(creatives[0].id);
    }
  }, [creatives, selectedCreativeId]);

  useEffect(() => {
    if (!test) return;
    api
      .listSplitTestComments(test.id)
      .then(setComments)
      .catch(() => setComments([]));
  }, [test]);

  if (!test) {
    return (
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-6 text-sm text-[#586A61]">
        No active split tests yet. Generate two variants in AI Studio to launch a test.
      </section>
    );
  }

  async function handleSyncAmazon() {
    if (!test) return;
    setSyncing(true);
    try {
      await api.syncSplitTest(test.id);
      await onRefresh();
    } finally {
      setSyncing(false);
    }
  }

  async function handleUploadCreativeToTest() {
    if (!test || !selectedCreativeId) return;
    setUploadingCreative(true);
    setUploadNotice(null);
    setUploadError(null);
    try {
      const res = await api.uploadCreativeToSplitTest(test.id, {
        creative_id: selectedCreativeId,
        target_slot: targetSlot,
        ad_group_id: "adg_sb_v4_exact_01",
      });
      setUploadNotice(
        `${res.message} (adId: ${res.amazon_ad_id} · Status: ${res.moderation_status})`
      );
      const updatedComments = await api.listSplitTestComments(test.id);
      setComments(updatedComments);
      await onRefresh();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload to SB v4 failed");
    } finally {
      setUploadingCreative(false);
    }
  }

  async function handlePostTestComment(e: React.FormEvent) {
    e.preventDefault();
    if (!test || !commentBody.trim()) return;
    setPostingComment(true);
    try {
      const created = await api.addSplitTestComment(test.id, {
        author_name:
          commentRole === "brand"
            ? "Maya Lin (Everleaf Brand)"
            : "Devon Brooks (Northstar Agency)",
        author_role: commentRole,
        body: commentBody.trim(),
        action_tag: commentTag,
      });
      setComments((prev) => [...prev, created]);
      setCommentBody("");
    } finally {
      setPostingComment(false);
    }
  }

  async function handleAsk(customPrompt?: string) {
    if (!test) return;
    const q = (customPrompt ?? question).trim();
    if (!q) return;
    setAsking(true);
    try {
      const reply = await api.askStrategist({
        split_test_id: test.id,
        question: q,
      });
      setStrategistReply(reply);
      if (!customPrompt) setQuestion("");
    } finally {
      setAsking(false);
    }
  }

  const winnerIsB = test.winner === "variant_b";
  const v4Count = sbStructure.filter((c) => c.is_v4_split_test_ready).length;
  const legacyCount = sbStructure.filter((c) => !c.is_v4_split_test_ready).length;

  return (
    <div className="space-y-4">
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden flex flex-col">
        {/* Header */}
        <div className="bg-[#063B23] text-[#F8F6F0] px-4 py-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <BarChart3 className="w-4 h-4 text-[#A8D5BA]" />
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg tracking-wide font-bold uppercase">
              4) Sponsored Brands Split Tests &amp; In-Test Discussion
            </h2>
            <span className="text-[11px] bg-white/10 text-[#C8DDD0] px-2 py-0.5 rounded-full">
              SB v4 Multi-Ad Synced
            </span>
          </div>
          <button
            onClick={handleSyncAmazon}
            disabled={syncing}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white transition-colors cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncing ? "animate-spin" : ""}`} />
            Sync Metrics
          </button>
        </div>

        <div className="p-4 grid grid-cols-1 xl:grid-cols-12 gap-4 flex-1">
          {/* Left: Variant A vs Variant B + 1-Click Upload Creative Bar */}
          <div className="xl:col-span-7 flex flex-col justify-between gap-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 relative">
              {[
                { key: "variant_a", label: "Variant A", data: test.variant_a, isWinner: !winnerIsB },
                { key: "variant_b", label: "Variant B", data: test.variant_b, isWinner: winnerIsB },
              ].map((item) => (
                <div
                  key={item.key}
                  className={`relative rounded-xl border p-3 bg-white flex flex-col justify-between ${
                    item.isWinner
                      ? "border-[#0A5C36] ring-2 ring-[#0A5C36]/20"
                      : "border-[#DCE3DC]"
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold text-[#1C2421]">{item.label}</span>
                      {item.isWinner && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white shadow-xs">
                          <Trophy className="w-3 h-3" /> Winner
                        </span>
                      )}
                    </div>

                    <div className="flex gap-2.5 items-center">
                      <img
                        src={resolveMediaUrl(item.data.image_url)}
                        alt={item.data.headline}
                        className="w-16 h-16 rounded-lg object-cover border border-[#E4EAE4] shrink-0"
                      />
                      <div className="min-w-0">
                        <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#0A5C36]/12 text-[#0A5C36]">
                          {item.data.ad_type}
                        </span>
                        <div className="text-xs font-bold text-[#1C2421] leading-snug mt-1 line-clamp-2">
                          {item.data.headline}
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 pt-2.5 border-t border-[#ECEFE9] grid grid-cols-3 gap-1 text-center">
                    <div>
                      <div className="text-[10px] font-semibold text-[#5E6E66]">CTR</div>
                      <div className="text-sm font-bold text-[#1C2421]">{item.data.ctr}%</div>
                    </div>
                    <div>
                      <div className="text-[10px] font-semibold text-[#5E6E66]">CVR</div>
                      <div className="text-sm font-bold text-[#1C2421]">{item.data.cvr}%</div>
                    </div>
                    <div>
                      <div className="text-[10px] font-semibold text-[#5E6E66]">ROAS</div>
                      <div
                        className={`text-sm font-bold ${
                          item.isWinner ? "text-[#0A5C36]" : "text-[#1C2421]"
                        }`}
                      >
                        {item.data.roas}x
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Winner & Confidence Bar */}
            <div className="rounded-xl bg-[#F1F5F2] border border-[#CFE0D4] px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-bold text-[#063B23]">
                Winner: {winnerIsB ? "Variant B" : "Variant A"} · {test.campaign_name}
              </span>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-[#3C4F45]">
                  Confidence: {test.confidence_level}%
                </span>
                <div className="w-20 h-2 rounded-full bg-white overflow-hidden border border-[#C7D7CC]">
                  <div
                    className="h-full bg-[#0A5C36]"
                    style={{ width: `${test.confidence_level}%` }}
                  />
                </div>
              </div>
            </div>

            {/* 1-Click Upload Creative Directly into This SB v4 Split Test */}
            {creatives.length > 0 && (
              <div className="rounded-xl bg-white border border-[#CFE0D4] p-3 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-[#063B23] flex items-center gap-1.5">
                    <UploadCloud className="w-3.5 h-3.5 text-[#0A5C36]" />
                    Push Creative into This SB v4 Split Test
                  </div>
                  <span className="text-[10px] font-mono text-[#56685F]">
                    POST /assets/register → POST /sb/v4/ads
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={selectedCreativeId}
                    onChange={(e) => setSelectedCreativeId(e.target.value)}
                    className="flex-1 min-w-[180px] rounded-lg border border-[#CFD8D0] bg-[#FAFBF9] px-2.5 py-1.5 text-xs text-[#1C2421] focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                  >
                    {creatives.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.variant_label}: {c.headline} ({c.ad_type})
                      </option>
                    ))}
                  </select>
                  <select
                    value={targetSlot}
                    onChange={(e) => setTargetSlot(e.target.value as "variant_a" | "variant_b")}
                    className="rounded-lg border border-[#CFD8D0] bg-[#FAFBF9] px-2.5 py-1.5 text-xs font-semibold text-[#1C2421]"
                  >
                    <option value="variant_a">Swap Variant A</option>
                    <option value="variant_b">Swap Variant B</option>
                  </select>
                  <button
                    type="button"
                    onClick={handleUploadCreativeToTest}
                    disabled={uploadingCreative || !selectedCreativeId}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                  >
                    {uploadingCreative ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <UploadCloud className="w-3.5 h-3.5" />
                    )}
                    Upload to SB v4
                  </button>
                </div>
                {uploadNotice && (
                  <div className="text-[11px] text-[#063B23] bg-[#EDF5F0] border border-[#C6DDCE] rounded-lg px-2.5 py-1.5 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                    <span>{uploadNotice}</span>
                  </div>
                )}
                {uploadError && (
                  <div className="text-[11px] text-rose-900 bg-rose-50 border border-rose-200 rounded-lg px-2.5 py-1.5">
                    {uploadError}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Right: AI Strategist Chat Box */}
          <div className="xl:col-span-5 rounded-xl border border-[#D4DDD6] bg-white p-3.5 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-center justify-between pb-2 border-b border-[#EBF0EB]">
                <div className="flex items-center gap-2">
                  <div className="w-7 h-7 rounded-lg bg-[#0A5C36] text-white flex items-center justify-center">
                    <Bot className="w-4 h-4" />
                  </div>
                  <span className="text-xs font-bold text-[#1C2421]">AI Strategist</span>
                </div>
                <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#F1F5F2] text-[#0A5C36]">
                  MCP Connected
                </span>
              </div>

              <div className="mt-2.5 space-y-2.5 text-xs text-[#24302A] leading-relaxed">
                {strategistReply ? (
                  <>
                    <div className="rounded-xl bg-[#F4F7F5] border border-[#DCE6DF] p-2.5">
                      {strategistReply.answer}
                    </div>
                    {!compact && strategistReply.creative_drivers.length > 0 && (
                      <div className="space-y-1">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#0A5C36]">
                          Key Keyword &amp; Creative Drivers
                        </div>
                        <ul className="space-y-1 text-[11px] text-[#3F4F47]">
                          {strategistReply.creative_drivers.map((d, i) => (
                            <li key={i} className="flex gap-1.5">
                              <Sparkles className="w-3 h-3 text-[#0A5C36] shrink-0 mt-0.5" />
                              <span>{d}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="rounded-xl bg-[#F4F7F5] border border-[#DCE6DF] p-3">
                    Water Bottle <strong>Travel</strong> keywords are hitting <strong>0.85% CTR</strong>,
                    while <strong>School</strong> keywords using the Travel creative drop to{" "}
                    <strong>0.40% CTR</strong>. Ask me which campaigns need a new creative swap!
                  </div>
                )}

                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() =>
                      handleAsk("Which keyword clusters have lower CTR from a creative mismatch?")
                    }
                    className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-[#EEF4F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] transition-colors cursor-pointer"
                  >
                    Keyword Mismatches
                  </button>
                  <button
                    type="button"
                    onClick={() => handleAsk("Recommend next creative campaign updates")}
                    className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-[#EEF4F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] transition-colors cursor-pointer"
                  >
                    Next Campaign Swaps
                  </button>
                </div>
              </div>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAsk();
              }}
              className="space-y-1.5"
            >
              <div className="flex items-center gap-1.5">
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask about keywords, CTR, or creative swaps..."
                  className="flex-1 rounded-lg border border-[#CFD8D0] px-3 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                />
                <button
                  type="submit"
                  disabled={asking}
                  className="p-2 rounded-lg bg-[#063B23] hover:bg-[#0A5C36] text-white cursor-pointer disabled:opacity-60"
                >
                  {asking ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Send className="w-3.5 h-3.5" />
                  )}
                </button>
              </div>
              <div className="text-[10px] text-[#6B7A72]">
                Also queryable live from Claude/ChatGPT via AdFlight MCP (/mcp).
              </div>
            </form>
          </div>
        </div>
      </section>

      {/* IN-TEST SPLIT-TEST DISCUSSION THREAD (full view) */}
      {!compact && (
        <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
          <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-[#A8D5BA]" />
              <h3 className="font-[family-name:var(--font-barlow-condensed)] text-lg font-bold uppercase tracking-wide">
                In-Test Discussion — {test.name} ({comments.length})
              </h3>
            </div>
            <span className="text-[11px] text-[#C8DDD0]">
              Discuss Variant A vs Variant B performance &amp; log pause/scale decisions directly inside the test
            </span>
          </div>

          <div className="p-5 space-y-4">
            <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
              {comments.map((c) => {
                const tagMeta = ACTION_TAG_STYLES[c.action_tag] || ACTION_TAG_STYLES.note;
                return (
                  <div
                    key={c.id}
                    className="rounded-xl bg-white border border-[#DCE3DC] p-3.5 space-y-1.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-[#1C2421]">{c.author_name}</span>
                        <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded bg-[#F1F5F2] text-[#3F5349]">
                          {c.author_role.replace("_", " ")}
                        </span>
                      </div>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${tagMeta.cls}`}>
                        {tagMeta.label}
                      </span>
                    </div>
                    <p className="text-xs text-[#2B3A32] leading-relaxed">{c.body}</p>
                  </div>
                );
              })}
            </div>

            <form
              onSubmit={handlePostTestComment}
              className="rounded-xl bg-white border border-[#CFD8D0] p-3 space-y-2.5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={commentRole}
                  onChange={(e) => setCommentRole(e.target.value as "brand" | "agency")}
                  className="rounded-lg border border-[#CFD8D0] px-2.5 py-1 text-xs font-semibold text-[#1C2421]"
                >
                  <option value="brand">Maya Lin (Brand)</option>
                  <option value="agency">Devon Brooks (Agency)</option>
                </select>
                <select
                  value={commentTag}
                  onChange={(e) =>
                    setCommentTag(
                      e.target.value as "note" | "scale_winner" | "pause_loser" | "iterate"
                    )
                  }
                  className="rounded-lg border border-[#CFD8D0] px-2.5 py-1 text-xs font-semibold text-[#063B23]"
                >
                  <option value="note">Tag: Note</option>
                  <option value="scale_winner">Tag: Scale Winner</option>
                  <option value="pause_loser">Tag: Pause Loser</option>
                  <option value="iterate">Tag: Next Iteration</option>
                </select>
              </div>
              <div className="flex items-center gap-2">
                <input
                  value={commentBody}
                  onChange={(e) => setCommentBody(e.target.value)}
                  placeholder="Discuss this split test's CTR/ROAS, moderation status, or next creative swap..."
                  className="flex-1 rounded-lg border border-[#CFD8D0] px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                />
                <button
                  type="submit"
                  disabled={postingComment || !commentBody.trim()}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                >
                  {postingComment ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Send className="w-3.5 h-3.5" />
                  )}
                  Post in Test
                </button>
              </div>
            </form>
          </div>
        </section>
      )}

      {/* SPONSORED BRANDS (SB v4) CAMPAIGN STRUCTURE AUDIT (full view) */}
      {!compact && sbStructure.length > 0 && (
        <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
          <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-[#A8D5BA]" />
              <h3 className="font-[family-name:var(--font-barlow-condensed)] text-lg font-bold uppercase tracking-wide">
                Sponsored Brands (SB v4) Campaign Structure Audit
              </h3>
            </div>
            <div className="flex items-center gap-2 text-[11px]">
              <span className="px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white font-semibold">
                {v4Count} SB v4 Multi-Ad Ready
              </span>
              {legacyCount > 0 && (
                <span className="px-2.5 py-0.5 rounded-full bg-amber-400/20 text-amber-200 font-semibold">
                  {legacyCount} Legacy v3 Flagged
                </span>
              )}
            </div>
          </div>

          <div className="p-5 space-y-4">
            {sbStructure.map((cmp) => (
              <div
                key={cmp.campaign_id}
                className={`rounded-xl border p-4 space-y-3 ${
                  cmp.is_v4_split_test_ready
                    ? "bg-white border-[#CFE0D4]"
                    : "bg-amber-50/50 border-amber-300"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-[#1C2421]">{cmp.campaign_name}</span>
                      {cmp.is_v4_split_test_ready ? (
                        <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                          <ShieldCheck className="w-3 h-3" /> SB v4 Multi-Ad Ready
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-amber-600 text-white">
                          <AlertTriangle className="w-3 h-3" /> Legacy v3 — Migrate to v4
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] font-mono text-[#5B6B63] mt-0.5">
                      campaignId: {cmp.campaign_id} · Daily Budget: ${cmp.daily_budget.toFixed(0)} · Goal: {cmp.goal}
                    </div>
                  </div>
                </div>

                {/* Ad Groups -> Variant Ads Tree */}
                <div className="space-y-2.5">
                  {cmp.ad_groups.map((ag) => (
                    <div
                      key={ag.ad_group_id}
                      className="rounded-lg bg-[#F8FAF8] border border-[#E1E9E2] p-3 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="flex items-center gap-1.5 font-bold text-[#063B23]">
                          <GitBranch className="w-3.5 h-3.5 text-[#0A5C36]" />
                          Ad Group: {ag.name}
                          <span className="font-mono text-[10px] font-normal text-[#5B6B63]">
                            ({ag.ad_group_id})
                          </span>
                        </div>
                        <span className="text-[11px] text-[#4E6057]">
                          {ag.active_keywords_count} shared keywords · {ag.ads.length} active ad(s)
                        </span>
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                        {ag.ads.map((adNode) => (
                          <div
                            key={adNode.ad_id}
                            className="rounded-lg bg-white border border-[#DCE3DC] p-3 space-y-1.5"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-1">
                              <span className="text-xs font-bold text-[#1C2421]">
                                {adNode.variant_label}
                              </span>
                              <span
                                className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                                  adNode.moderation_status === "APPROVED"
                                    ? "bg-emerald-100 text-emerald-900"
                                    : "bg-amber-100 text-amber-900"
                                }`}
                              >
                                {adNode.moderation_status}
                              </span>
                            </div>
                            <div className="text-xs text-[#2B3A32] font-medium">{adNode.headline}</div>
                            <div className="text-[10px] font-mono text-[#5B6B63] truncate">
                              adId: {adNode.ad_id} · asset: {adNode.custom_image_asset_id}
                            </div>
                            <div className="flex items-center gap-3 pt-1 text-[11px] font-semibold text-[#1C2421]">
                              <span>CTR: {adNode.ctr}%</span>
                              <span>CVR: {adNode.cvr}%</span>
                              <span className="text-[#0A5C36]">ROAS: {adNode.roas}x</span>
                              <span className="text-[#5B6B63] font-normal">
                                ({adNode.impressions.toLocaleString()} impr)
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Audit Notes */}
                <ul className="space-y-1 text-[11px] text-[#3B4C43] pt-1">
                  {cmp.audit_notes.map((note, idx) => (
                    <li key={idx} className="flex items-start gap-1.5">
                      <CheckCircle2
                        className={`w-3.5 h-3.5 shrink-0 mt-0.5 ${
                          cmp.is_v4_split_test_ready ? "text-[#0A5C36]" : "text-amber-600"
                        }`}
                      />
                      <span>{note}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Keyword-to-Creative Mismatch Intelligence (full view) */}
      {!compact && (
        <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
          <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-300" />
              <h3 className="font-[family-name:var(--font-barlow-condensed)] text-lg font-bold uppercase tracking-wide">
                Keyword-to-Creative Mismatch Opportunities ({keywordMismatches.length})
              </h3>
            </div>
            <span className="text-[11px] text-[#C8DDD0]">
              Compare CTR across keyword clusters to trigger targeted creative updates
            </span>
          </div>

          <div className="p-5 space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {keywordMismatches.map((opp, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 flex flex-col justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-[#1C2421]">{opp.product_name}</span>
                      <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-rose-100 text-rose-900">
                        -{opp.ctr_gap_pct}% CTR vs {opp.benchmark_cluster}
                      </span>
                    </div>
                    <p className="text-xs text-[#33433B] mt-2 leading-relaxed">
                      {opp.recommended_action}
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {opp.keywords.map((kw) => (
                        <span
                          key={kw}
                          className="text-[10px] font-mono bg-white border border-[#D8E0D8] px-2 py-0.5 rounded"
                        >
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>

                  {onCreateFromMismatch && (
                    <button
                      onClick={() => onCreateFromMismatch(opp.suggested_creative_brief)}
                      className="w-full py-2 px-3 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold inline-flex items-center justify-center gap-1.5 cursor-pointer"
                    >
                      <Wand2 className="w-3.5 h-3.5" />
                      Generate {opp.keyword_cluster}-Focused Creative in AI Studio
                    </button>
                  )}
                </div>
              ))}
            </div>

            {/* Raw Keyword Breakdown Table */}
            <div className="overflow-x-auto bg-white rounded-xl border border-[#DCE3DC]">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-[#DCE3DC] bg-[#F4F6F3] text-[#4E6057]">
                    <th className="py-2.5 px-3">Product</th>
                    <th className="py-2.5 px-3">Keyword Cluster</th>
                    <th className="py-2.5 px-3">Search Keyword</th>
                    <th className="py-2.5 px-3">Active Creative</th>
                    <th className="py-2.5 px-3 text-right">CTR</th>
                    <th className="py-2.5 px-3 text-right">CVR</th>
                    <th className="py-2.5 px-3 text-right">ROAS</th>
                  </tr>
                </thead>
                <tbody>
                  {keywordPerformance.map((row) => (
                    <tr key={row.id} className="border-b border-[#EEF2EE]">
                      <td className="py-2.5 px-3 font-semibold text-[#1C2421]">{row.product_name}</td>
                      <td className="py-2.5 px-3">
                        <span className="px-2 py-0.5 rounded-full bg-[#EDF4EF] text-[#063B23] font-semibold text-[11px]">
                          {row.keyword_cluster}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 font-mono text-[11px]">{row.keyword}</td>
                      <td className="py-2.5 px-3 text-[#4F6057]">{row.active_creative_theme}</td>
                      <td
                        className={`py-2.5 px-3 text-right font-bold ${
                          row.ctr < 0.45 ? "text-rose-700" : "text-[#0A5C36]"
                        }`}
                      >
                        {row.ctr}%
                      </td>
                      <td className="py-2.5 px-3 text-right">{row.cvr}%</td>
                      <td className="py-2.5 px-3 text-right font-semibold">{row.roas}x</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
