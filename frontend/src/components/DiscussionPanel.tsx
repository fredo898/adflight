"use client";

import React, { useState } from "react";
import {
  Check,
  CheckCircle2,
  ClipboardList,
  CloudUpload,
  ExternalLink,
  Link2,
  Loader2,
  XCircle,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { CreativeVariant } from "@/lib/types";

interface DiscussionPanelProps {
  creatives: CreativeVariant[];
  onRefresh: () => Promise<void>;
}

const STATUS_STYLE: Record<string, string> = {
  approved: "bg-emerald-100 text-emerald-900 border-emerald-300",
  published: "bg-[#0A5C36] text-white border-[#0A5C36]",
  not_approved: "bg-rose-100 text-rose-900 border-rose-300",
  pending: "bg-amber-100 text-amber-900 border-amber-300",
};

export function DiscussionPanel({ creatives, onRefresh }: DiscussionPanelProps) {
  const [filter, setFilter] = useState<"all" | "pending" | "approved" | "not_approved">("all");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const origin = typeof window !== "undefined" ? window.location.origin : "";

  const filtered = creatives.filter((c) => {
    if (filter === "all") return true;
    if (filter === "approved") return c.approval_status === "approved" || c.approval_status === "published";
    return c.approval_status === filter;
  });

  async function handleDecision(creative: CreativeVariant, decision: "approved" | "not_approved") {
    setBusyId(creative.id);
    setNotice(null);
    try {
      await api.updateCreativeStatus(creative.id, {
        approval_status: decision,
        reviewer_name: "In-App Review",
        reviewer_note:
          decision === "approved"
            ? "Approved for Amazon Ads launch."
            : "Marked Not Approved — needs creative revision.",
      });
      setNotice(
        decision === "approved"
          ? `"${creative.headline}" marked APPROVED.`
          : `"${creative.headline}" marked NOT APPROVED.`
      );
      await onRefresh();
    } finally {
      setBusyId(null);
    }
  }

  async function handlePushAmazon(creative: CreativeVariant) {
    setBusyId(creative.id);
    setNotice(null);
    try {
      const log = await api.publishToAmazon({
        creative_id: creative.id,
        campaign_id: "cmp_bottle_school_01",
        ad_group_id: "adg_school_exact",
        marketplace: "US",
        require_approval: true,
      });
      setNotice(`Pushed "${creative.headline}" to Amazon Ads (Job ${log.job_id} — ${log.status}).`);
      await onRefresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Creative must be Approved before pushing.");
    } finally {
      setBusyId(null);
    }
  }

  function copySingleLink(creative: CreativeVariant) {
    const url = `${origin}/review/${creative.share_token}`;
    navigator.clipboard?.writeText(url);
    setCopiedKey(creative.id);
    setNotice(`Copied review link for "${creative.headline}" — paste into Monday.com, Notion, or Slack.`);
    setTimeout(() => setCopiedKey(null), 1600);
  }

  function copyBatchForMondayOrNotion() {
    const lines = [
      "| Creative | Format | Status | Approval Link |",
      "| :--- | :--- | :--- | :--- |",
      ...creatives.map(
        (c) =>
          `| **${c.brand_name} — ${c.variant_label}**: ${c.headline} | ${c.ad_type} | ${c.approval_status
            .replace("_", " ")
            .toUpperCase()} | ${origin}/review/${c.share_token} |`
      ),
    ];
    navigator.clipboard?.writeText(lines.join("\n"));
    setCopiedKey("batch");
    setNotice("Copied all creative approval links as a paste-ready table for Monday.com & Notion.");
    setTimeout(() => setCopiedKey(null), 2000);
  }

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-[family-name:var(--font-barlow-condensed)] text-xl tracking-wide font-bold uppercase leading-none">
            Creative Approvals &amp; Shareable Links
          </h2>
          <p className="text-[11px] text-[#C8DDD0] mt-1">
            Approve or Reject inside the app, or copy individual / batch links into Monday.com, Notion, or Slack for client sign-off
          </p>
        </div>

        <button
          onClick={copyBatchForMondayOrNotion}
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3.5 py-2 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white transition-colors cursor-pointer"
        >
          {copiedKey === "batch" ? <Check className="w-3.5 h-3.5" /> : <ClipboardList className="w-3.5 h-3.5" />}
          {copiedKey === "batch" ? "Copied Table!" : "Copy Links for Monday / Notion"}
        </button>
      </div>

      {/* Filter Bar */}
      <div className="px-5 py-3 border-b border-[#E1E7E0] bg-white flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-1.5">
          {(
            [
              ["all", "All Creatives"],
              ["pending", "Pending Review"],
              ["approved", "Approved"],
              ["not_approved", "Not Approved"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setFilter(key)}
              className={`px-3 py-1 rounded-full text-xs font-semibold border transition-colors cursor-pointer ${
                filter === key
                  ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                  : "bg-[#F8F6F0] text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="text-xs text-[#54645C]">
          Showing <strong>{filtered.length}</strong> of {creatives.length} creatives
        </div>
      </div>

      {notice && (
        <div className="px-5 py-2.5 bg-[#E9F3EC] border-b border-[#CBE0D2] text-xs font-semibold text-[#063B23] flex items-center gap-1.5">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {notice}
        </div>
      )}

      {/* Clean Approve / Not Approved Grid */}
      <div className="p-5 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {filtered.map((creative) => {
          const isApproved =
            creative.approval_status === "approved" || creative.approval_status === "published";
          const isRejected = creative.approval_status === "not_approved";
          const reviewUrl = `${origin}/review/${creative.share_token}`;

          return (
            <div
              key={creative.id}
              className="rounded-2xl border border-[#D8E0D8] bg-white overflow-hidden flex flex-col justify-between shadow-2xs"
            >
              <div>
                <div className="px-4 pt-3.5 pb-2.5 flex items-center justify-between gap-2 border-b border-[#EEF2EE]">
                  <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                    {creative.ad_type}
                  </span>
                  <span
                    className={`text-[10px] font-bold uppercase px-2.5 py-0.5 rounded-full border ${
                      STATUS_STYLE[creative.approval_status] || STATUS_STYLE.pending
                    }`}
                  >
                    {creative.approval_status.replace("_", " ")}
                  </span>
                </div>

                <div className="p-4 pb-3">
                  <div className="text-[11px] font-bold uppercase text-[#56685F]">
                    {creative.brand_name} · {creative.variant_label}
                  </div>
                  <h3 className="text-sm font-bold text-[#1C2421] mt-0.5 leading-snug">
                    {creative.headline}
                  </h3>
                  <p className="text-xs text-[#54645C] mt-1 line-clamp-2">{creative.body_copy}</p>
                </div>

                <div className="mx-4 rounded-xl overflow-hidden aspect-[16/10] bg-[#1C2421] border border-[#E4EAE4]">
                  {creative.video_url ? (
                    <video
                      src={resolveMediaUrl(creative.video_url)}
                      poster={resolveMediaUrl(creative.image_url)}
                      controls
                      muted
                      loop
                      playsInline
                      className="w-full h-full object-cover bg-black"
                    />
                  ) : (
                    <img
                      src={resolveMediaUrl(creative.image_url)}
                      alt={creative.headline}
                      className="w-full h-full object-cover"
                    />
                  )}
                </div>

                {creative.reviewer_note && (
                  <div className="mx-4 mt-2.5 px-2.5 py-1.5 rounded-lg bg-[#F6F5EF] border border-[#E2E7E0] text-[11px] text-[#3F4F47]">
                    {creative.reviewer_note}
                  </div>
                )}
              </div>

              <div className="p-4 space-y-2.5">
                {/* Binary Approve / Not Approved Buttons */}
                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => handleDecision(creative, "approved")}
                    disabled={busyId === creative.id}
                    className={`py-2 px-3 rounded-xl text-xs font-bold inline-flex items-center justify-center gap-1.5 transition-all cursor-pointer border ${
                      isApproved
                        ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                        : "bg-white hover:bg-[#EBF4EE] text-[#0A5C36] border-[#0A5C36]/40"
                    }`}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Approved
                  </button>
                  <button
                    onClick={() => handleDecision(creative, "not_approved")}
                    disabled={busyId === creative.id}
                    className={`py-2 px-3 rounded-xl text-xs font-bold inline-flex items-center justify-center gap-1.5 transition-all cursor-pointer border ${
                      isRejected
                        ? "bg-rose-600 text-white border-rose-600"
                        : "bg-white hover:bg-rose-50 text-rose-700 border-rose-300"
                    }`}
                  >
                    <XCircle className="w-3.5 h-3.5" />
                    Not Approved
                  </button>
                </div>

                {/* Shareable Link Row for Monday.com / Notion */}
                <div className="flex items-center gap-1.5 bg-[#F4F6F3] border border-[#DCE3DC] rounded-lg px-2.5 py-1.5">
                  <Link2 className="w-3.5 h-3.5 text-[#0A5C36] shrink-0" />
                  <span className="text-[11px] font-mono text-[#3F4F47] truncate flex-1">
                    /review/{creative.share_token}
                  </span>
                  <button
                    onClick={() => copySingleLink(creative)}
                    className="text-[11px] font-bold text-[#0A5C36] hover:underline cursor-pointer shrink-0"
                  >
                    {copiedKey === creative.id ? "Copied" : "Copy"}
                  </button>
                  <a
                    href={reviewUrl}
                    target="_blank"
                    rel="noreferrer"
                    title="Open client review link"
                    className="text-[#4B5D54] hover:text-[#0A5C36] shrink-0"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>

                {/* Push Approved Creative to Amazon Ads */}
                <button
                  onClick={() => handlePushAmazon(creative)}
                  disabled={busyId === creative.id || !isApproved}
                  className="w-full py-2 px-3 rounded-xl bg-[#063B23] hover:bg-[#0A5C36] disabled:bg-[#C6D1C8] text-white text-xs font-bold inline-flex items-center justify-center gap-1.5 transition-colors cursor-pointer disabled:cursor-not-allowed"
                >
                  {busyId === creative.id ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <CloudUpload className="w-3.5 h-3.5" />
                  )}
                  {isApproved ? "Push Approved to Amazon Ads" : "Approve First to Push"}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
