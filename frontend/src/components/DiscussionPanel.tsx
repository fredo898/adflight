"use client";

import React, { useMemo, useState } from "react";
import {
  CheckCircle2,
  CloudUpload,
  Loader2,
  MapPin,
  MessageSquareText,
  Plus,
  Send,
  ShieldCheck,
  X,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { CreativeThread, CreativeVariant } from "@/lib/types";

interface DiscussionPanelProps {
  threads: CreativeThread[];
  creatives: CreativeVariant[];
  focusedCreativeId: string | null;
  onRefresh: () => Promise<void>;
}

const ROLE_STYLES: Record<string, string> = {
  brand: "bg-[#0A5C36] text-white",
  agency: "bg-[#1C2421] text-[#F8F6F0]",
  compliance: "bg-amber-700 text-white",
  ai_strategist: "bg-[#137A4B] text-white",
};

const DECISION_BADGES: Record<string, string> = {
  approved: "bg-emerald-100 text-emerald-900 border-emerald-300",
  request_changes: "bg-rose-100 text-rose-900 border-rose-300",
  suggestion: "bg-sky-100 text-sky-900 border-sky-300",
  note: "bg-[#F0EFE8] text-[#3B4B43] border-[#D7DFD8]",
};

export function DiscussionPanel({
  threads,
  creatives,
  focusedCreativeId,
  onRefresh,
}: DiscussionPanelProps) {
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null);
  const [showNewThread, setShowNewThread] = useState(false);

  // New thread state
  const [newCreativeId, setNewCreativeId] = useState(
    focusedCreativeId || creatives[0]?.id || ""
  );
  const [newTitle, setNewTitle] = useState("");
  const [newTopic, setNewTopic] = useState("Creative Direction");

  // Reply & Pin state
  const [authorName, setAuthorName] = useState("Maya Lin (Everleaf Brand)");
  const [authorRole, setAuthorRole] = useState<"brand" | "agency" | "compliance" | "ai_strategist">("brand");
  const [decisionTag, setDecisionTag] = useState<"note" | "suggestion" | "request_changes" | "approved">("note");
  const [body, setBody] = useState("");
  const [draftPin, setDraftPin] = useState<{ x: number; y: number } | null>(null);
  const [pinLabel, setPinLabel] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const activeThread = useMemo(() => {
    if (selectedThreadId) {
      const found = threads.find((t) => t.id === selectedThreadId);
      if (found) return found;
    }
    if (focusedCreativeId) {
      const match = threads.find((t) => t.creative_id === focusedCreativeId);
      if (match) return match;
    }
    return threads[0] || null;
  }, [threads, selectedThreadId, focusedCreativeId]);

  const activeCreative = useMemo(() => {
    if (!activeThread) return creatives[0] || null;
    return creatives.find((c) => c.id === activeThread.creative_id) || null;
  }, [activeThread, creatives]);

  const pinnedMessages = useMemo(
    () =>
      (activeThread?.messages || []).filter(
        (m) => typeof m.pin_x === "number" && typeof m.pin_y === "number"
      ),
    [activeThread]
  );

  function handleCanvasClick(e: React.MouseEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = Math.round(((e.clientX - rect.left) / rect.width) * 1000) / 10;
    const y = Math.round(((e.clientY - rect.top) / rect.height) * 1000) / 10;
    setDraftPin({ x, y });
  }

  async function handleCreateThread(e: React.FormEvent) {
    e.preventDefault();
    const targetCreativeId = newCreativeId || creatives[0]?.id;
    if (!targetCreativeId || !newTitle.trim()) return;
    setSubmitting(true);
    try {
      const created = await api.createThread({
        creative_id: targetCreativeId,
        title: newTitle.trim(),
        topic: newTopic,
        brand_stakeholder: "Maya Lin (Everleaf Brand Lead)",
        agency_lead: "Devon Brooks (Northstar Agency)",
        initial_message: {
          author_name: authorName,
          author_role: authorRole,
          body: `Opened creative review on "${newTopic}" for team sign-off.`,
          decision_tag: "note",
        },
      });
      setSelectedThreadId(created.id);
      setShowNewThread(false);
      setNewTitle("");
      await onRefresh();
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePostMessage(e: React.FormEvent) {
    e.preventDefault();
    if (!activeThread || !body.trim()) return;
    setSubmitting(true);
    setNotice(null);
    try {
      await api.addThreadMessage(activeThread.id, {
        author_name: authorName,
        author_role: authorRole,
        body: body.trim(),
        pin_x: draftPin?.x,
        pin_y: draftPin?.y,
        pin_label: draftPin ? pinLabel.trim() || "Visual note" : undefined,
        decision_tag: decisionTag,
      });
      setBody("");
      setDraftPin(null);
      setPinLabel("");
      setNotice(
        decisionTag === "approved"
          ? "Creative marked APPROVED — ready for DataDoe Amazon upload!"
          : "Comment added to review thread."
      );
      await onRefresh();
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePublishApproved() {
    if (!activeCreative) return;
    setPublishing(true);
    setNotice(null);
    try {
      const log = await api.publishToDataDoe({
        creative_id: activeCreative.id,
        campaign_id: "dd_cmp_everleaf_sb_01",
        ad_group_id: "dd_adg_brand_hero",
        marketplace: "US",
        require_approval: true,
      });
      setNotice(
        `Uploaded approved creative via DataDoe (Job ${log.datadoe_job_id} — ${log.status}).`
      );
      await onRefresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Approval required before upload.");
    } finally {
      setPublishing(false);
    }
  }

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <MessageSquareText className="w-5 h-5 text-[#A8D5BA]" />
          <div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-xl tracking-wide font-bold uppercase leading-none">
              Brand &amp; Agency Creative Review Room
            </h2>
            <p className="text-[11px] text-[#C8DDD0] mt-0.5">
              Click anywhere on the ad artwork to drop pinned feedback, verify Amazon compliance, and approve for DataDoe upload
            </p>
          </div>
        </div>
        <button
          onClick={() => setShowNewThread((v) => !v)}
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3.5 py-2 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" /> New Review Thread
        </button>
      </div>

      {/* Create Thread Bar */}
      {showNewThread && (
        <form
          onSubmit={handleCreateThread}
          className="p-4 bg-[#F1EFE7] border-b border-[#D9DFD7] grid grid-cols-1 md:grid-cols-12 gap-2.5 items-end"
        >
          <div className="md:col-span-4">
            <label className="block text-[11px] font-bold text-[#3D4E45] mb-1">Creative</label>
            <select
              value={newCreativeId || creatives[0]?.id || ""}
              onChange={(e) => setNewCreativeId(e.target.value)}
              className="w-full rounded-lg border border-[#C6D1C8] bg-white px-2.5 py-1.5 text-xs"
            >
              {creatives.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.variant_label} — {c.headline}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-4">
            <label className="block text-[11px] font-bold text-[#3D4E45] mb-1">Discussion Title</label>
            <input
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="e.g. Mobile headline contrast & logo spacing"
              className="w-full rounded-lg border border-[#C6D1C8] bg-white px-2.5 py-1.5 text-xs"
            />
          </div>
          <div className="md:col-span-2">
            <label className="block text-[11px] font-bold text-[#3D4E45] mb-1">Topic</label>
            <select
              value={newTopic}
              onChange={(e) => setNewTopic(e.target.value)}
              className="w-full rounded-lg border border-[#C6D1C8] bg-white px-2.5 py-1.5 text-xs"
            >
              <option>Creative Direction</option>
              <option>Copy &amp; Compliance</option>
              <option>Visual Hierarchy</option>
              <option>Amazon Policy</option>
              <option>Final Sign-Off</option>
            </select>
          </div>
          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-1.5 px-3 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold cursor-pointer"
            >
              Create Thread
            </button>
          </div>
        </form>
      )}

      {notice && (
        <div className="px-5 py-2.5 bg-[#E9F3EC] border-b border-[#CBE0D2] text-xs font-semibold text-[#063B23] flex items-center gap-1.5">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 min-h-[540px]">
        {/* Column 1: Thread Selector */}
        <div className="lg:col-span-3 border-r border-[#DCE3DC] bg-[#F7F5EE] p-3 space-y-2">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#4C5E55] px-1">
            Active Threads ({threads.length})
          </div>
          {threads.map((thread) => {
            const active = activeThread?.id === thread.id;
            return (
              <button
                key={thread.id}
                onClick={() => setSelectedThreadId(thread.id)}
                className={`w-full text-left p-3 rounded-xl border transition-all cursor-pointer ${
                  active
                    ? "bg-white border-[#0A5C36] shadow-xs"
                    : "bg-white/60 border-[#E0E6DF] hover:bg-white"
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[10px] font-bold uppercase text-[#0A5C36]">
                    {thread.topic}
                  </span>
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full capitalize ${
                      thread.status === "approved"
                        ? "bg-emerald-100 text-emerald-900"
                        : thread.status === "changes_requested"
                        ? "bg-rose-100 text-rose-900"
                        : "bg-amber-100 text-amber-900"
                    }`}
                  >
                    {thread.status.replace("_", " ")}
                  </span>
                </div>
                <div className="text-xs font-bold text-[#1C2421] mt-1 line-clamp-2">
                  {thread.title}
                </div>
                <div className="text-[11px] text-[#5B6B63] mt-1.5">
                  {thread.messages.length} comments
                </div>
              </button>
            );
          })}
        </div>

        {/* Column 2: Interactive Pin-Annotatable Creative Canvas */}
        <div className="lg:col-span-4 border-r border-[#DCE3DC] p-4 flex flex-col justify-between bg-white">
          {activeCreative ? (
            <>
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-[#063B23]">
                    Interactive Annotation Canvas
                  </span>
                  <span className="text-[11px] text-[#5B6B63]">Click image to pin</span>
                </div>

                {/* Ad Preview Container */}
                <div
                  onClick={handleCanvasClick}
                  className="relative rounded-xl overflow-hidden border-2 border-[#0A5C36]/25 cursor-crosshair select-none bg-[#F8F6F0]"
                >
                  <div className="p-3 bg-white border-b border-[#EAEFEA]">
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                      {activeCreative.ad_type}
                    </span>
                    <div className="text-sm font-bold text-[#1C2421] mt-1">
                      {activeCreative.headline}
                    </div>
                    <div className="text-xs text-[#54645C]">{activeCreative.body_copy}</div>
                  </div>
                  <div className="relative aspect-square">
                    <img
                      src={resolveMediaUrl(activeCreative.image_url)}
                      alt={activeCreative.headline}
                      className="w-full h-full object-cover"
                    />
                    {/* Existing Pins */}
                    {pinnedMessages.map((msg, i) => (
                      <div
                        key={msg.id}
                        style={{ left: `${msg.pin_x}%`, top: `${msg.pin_y}%` }}
                        title={`${msg.author_name}: ${msg.body}`}
                        className="absolute -translate-x-1/2 -translate-y-1/2 w-6 h-6 rounded-full bg-[#0A5C36] text-white border-2 border-white shadow-md flex items-center justify-center text-[11px] font-bold"
                      >
                        {i + 1}
                      </div>
                    ))}
                    {/* Draft Pin */}
                    {draftPin && (
                      <div
                        style={{ left: `${draftPin.x}%`, top: `${draftPin.y}%` }}
                        className="absolute -translate-x-1/2 -translate-y-1/2 w-7 h-7 rounded-full bg-amber-500 text-white border-2 border-white shadow-lg flex items-center justify-center animate-pulse"
                      >
                        <MapPin className="w-3.5 h-3.5" />
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-3 p-3 rounded-xl bg-[#F8F6F0] border border-[#DFE6DF] text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[#55665D]">Approval Status</span>
                    <span className="font-bold uppercase text-[#063B23]">
                      {activeCreative.approval_status.replace("_", " ")}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[#55665D]">AI Provider</span>
                    <span className="font-semibold">{activeCreative.model_name}</span>
                  </div>
                  {activeCreative.datadoe_creative_id && (
                    <div className="flex items-center justify-between">
                      <span className="text-[#55665D]">Amazon Creative ID</span>
                      <span className="font-mono text-[11px] text-[#0A5C36]">
                        {activeCreative.datadoe_creative_id}
                      </span>
                    </div>
                  )}
                </div>
              </div>

              <button
                onClick={handlePublishApproved}
                disabled={publishing}
                className="mt-4 w-full py-2.5 px-4 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-bold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60"
              >
                {publishing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <CloudUpload className="w-4 h-4" />
                )}
                Push Approved Creative via DataDoe
              </button>
            </>
          ) : (
            <div className="text-xs text-[#5E6E66]">Select or generate a creative first.</div>
          )}
        </div>

        {/* Column 3: Threaded Discussion Stream + Reply Box */}
        <div className="lg:col-span-5 flex flex-col justify-between bg-[#FDFBF7]">
          {activeThread ? (
            <>
              <div className="p-4 border-b border-[#E3E8E2] bg-white">
                <h3 className="text-sm font-bold text-[#1C2421]">{activeThread.title}</h3>
                <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1 text-[11px] text-[#55665D]">
                  <span>
                    <strong>Brand:</strong> {activeThread.brand_stakeholder}
                  </span>
                  <span>
                    <strong>Agency:</strong> {activeThread.agency_lead}
                  </span>
                </div>
              </div>

              <div className="p-4 space-y-3 overflow-y-auto max-h-[340px] flex-1">
                {activeThread.messages.map((msg, idx) => (
                  <div
                    key={msg.id}
                    className="rounded-xl bg-white border border-[#E1E7E0] p-3 shadow-2xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                            ROLE_STYLES[msg.author_role] || "bg-slate-700 text-white"
                          }`}
                        >
                          {msg.author_role.replace("_", " ")}
                        </span>
                        <span className="text-xs font-bold text-[#1C2421]">
                          {msg.author_name}
                        </span>
                      </div>
                      {msg.decision_tag && (
                        <span
                          className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border capitalize ${
                            DECISION_BADGES[msg.decision_tag] || DECISION_BADGES.note
                          }`}
                        >
                          {msg.decision_tag.replace("_", " ")}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-[#2B3731] leading-relaxed">{msg.body}</p>
                    {typeof msg.pin_x === "number" && (
                      <div className="mt-2 inline-flex items-center gap-1 text-[10px] font-semibold text-[#0A5C36] bg-[#EDF5F0] px-2 py-0.5 rounded-md">
                        <MapPin className="w-3 h-3" />
                        Pin #{idx + 1}: {msg.pin_label || "Annotation"} ({msg.pin_x}%, {msg.pin_y}%)
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* Composer */}
              <form
                onSubmit={handlePostMessage}
                className="p-4 border-t border-[#DDE4DD] bg-white space-y-2.5"
              >
                <div className="grid grid-cols-3 gap-2">
                  <input
                    value={authorName}
                    onChange={(e) => setAuthorName(e.target.value)}
                    placeholder="Your Name"
                    className="col-span-1 rounded-lg border border-[#CFD8D0] px-2.5 py-1.5 text-xs"
                  />
                  <select
                    value={authorRole}
                    onChange={(e) =>
                      setAuthorRole(
                        e.target.value as "brand" | "agency" | "compliance" | "ai_strategist"
                      )
                    }
                    className="col-span-1 rounded-lg border border-[#CFD8D0] px-2 py-1.5 text-xs"
                  >
                    <option value="brand">Brand Lead</option>
                    <option value="agency">Agency Director</option>
                    <option value="compliance">Compliance</option>
                    <option value="ai_strategist">Strategist</option>
                  </select>
                  <select
                    value={decisionTag}
                    onChange={(e) =>
                      setDecisionTag(
                        e.target.value as "note" | "suggestion" | "request_changes" | "approved"
                      )
                    }
                    className="col-span-1 rounded-lg border border-[#CFD8D0] px-2 py-1.5 text-xs font-semibold"
                  >
                    <option value="note">Comment / Note</option>
                    <option value="suggestion">Creative Idea</option>
                    <option value="request_changes">Request Changes</option>
                    <option value="approved">Approve Creative</option>
                  </select>
                </div>

                {draftPin && (
                  <div className="flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5 text-xs">
                    <MapPin className="w-3.5 h-3.5 text-amber-700 shrink-0" />
                    <span className="font-semibold text-amber-900">
                      Pinned ({draftPin.x}%, {draftPin.y}%)
                    </span>
                    <input
                      value={pinLabel}
                      onChange={(e) => setPinLabel(e.target.value)}
                      placeholder="Pin label (e.g. Logo contrast)"
                      className="flex-1 bg-white border border-amber-300 rounded px-2 py-0.5 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => setDraftPin(null)}
                      className="text-amber-700 hover:text-amber-950 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                )}

                <div className="flex gap-2">
                  <input
                    value={body}
                    onChange={(e) => setBody(e.target.value)}
                    placeholder="Add detailed creative feedback, Amazon copy check, or approval note..."
                    className="flex-1 rounded-lg border border-[#CFD8D0] px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                  />
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#063B23] hover:bg-[#0A5C36] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                  >
                    {decisionTag === "approved" ? (
                      <ShieldCheck className="w-3.5 h-3.5" />
                    ) : (
                      <Send className="w-3.5 h-3.5" />
                    )}
                    Post
                  </button>
                </div>
              </form>
            </>
          ) : (
            <div className="p-6 text-xs text-[#5E6E66]">No active creative discussion selected.</div>
          )}
        </div>
      </div>
    </section>
  );
}
