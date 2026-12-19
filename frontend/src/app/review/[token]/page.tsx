"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  CheckCircle2,
  Loader2,
  XCircle,
} from "lucide-react";
import { BiplaneLogo } from "@/components/BiplaneLogo";
import { api, resolveMediaUrl } from "@/lib/api";
import type { CreativeVariant } from "@/lib/types";

export default function PublicReviewPage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";
  const [creative, setCreative] = useState<CreativeVariant | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reviewerName, setReviewerName] = useState("");
  const [reviewerNote, setReviewerNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    api
      .getPublicReview(token)
      .then((data) => {
        setCreative(data);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Review link not found");
      })
      .finally(() => setLoading(false));
  }, [token]);

  async function submitDecision(decision: "approved" | "not_approved") {
    if (!token) return;
    setSubmitting(true);
    setSavedMessage(null);
    try {
      const updated = await api.submitPublicReviewDecision(token, {
        decision,
        reviewer_name: reviewerName.trim() || "Brand Reviewer",
        reviewer_note: reviewerNote.trim() || undefined,
      });
      setCreative(updated);
      setSavedMessage(
        decision === "approved"
          ? "Marked APPROVED. Your agency can now push this creative live to Amazon Ads."
          : "Marked NOT APPROVED. Your note has been logged for revisions."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit decision");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F8F6F0] flex flex-col">
      <header className="bg-[#063B23] text-[#F8F6F0] px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <BiplaneLogo className="w-16 h-9" />
          <div>
            <div className="font-[family-name:var(--font-barlow-condensed)] text-lg font-bold uppercase tracking-wide leading-none">
              AdFlight — Creative Approval Link
            </div>
            <div className="text-[11px] text-[#A8D5BA]">
              Review creative and click Approved or Not Approved
            </div>
          </div>
        </div>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Open Workspace
        </Link>
      </header>

      <main className="flex-1 max-w-3xl w-full mx-auto p-6">
        {loading ? (
          <div className="bg-white rounded-2xl border border-[#DCE3DC] p-10 text-center text-sm text-[#4F6057] flex items-center justify-center gap-2">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading creative review...
          </div>
        ) : error || !creative ? (
          <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-sm text-rose-900">
            {error || "Review link not found."}
          </div>
        ) : (
          <div className="bg-white rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-[#E7ECE6] flex flex-wrap items-center justify-between gap-2 bg-[#FDFBF7]">
              <div>
                <span className="text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#0A5C36] text-white">
                  {creative.ad_type}
                </span>
                <h1 className="text-lg font-bold text-[#1C2421] mt-1.5">
                  {creative.brand_name} — {creative.variant_label}
                </h1>
              </div>
              <span
                className={`text-xs font-bold uppercase px-3 py-1 rounded-full ${
                  creative.approval_status === "approved" || creative.approval_status === "published"
                    ? "bg-emerald-100 text-emerald-900"
                    : creative.approval_status === "not_approved"
                    ? "bg-rose-100 text-rose-900"
                    : "bg-amber-100 text-amber-900"
                }`}
              >
                Status: {creative.approval_status.replace("_", " ")}
              </span>
            </div>

            <div className="p-6 grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
              {/* Ad Preview */}
              <div className="md:col-span-6 rounded-xl border border-[#DCE3DC] overflow-hidden bg-[#F8F6F0]">
                <div className="p-3.5 bg-white border-b border-[#EAEFEA]">
                  <div className="text-base font-bold text-[#1C2421] leading-snug">
                    {creative.headline}
                  </div>
                  <div className="text-xs text-[#54645C] mt-1">{creative.body_copy}</div>
                </div>
                {creative.video_url ? (
                  <video
                    src={resolveMediaUrl(creative.video_url)}
                    poster={resolveMediaUrl(creative.image_url)}
                    controls
                    autoPlay
                    muted
                    loop
                    playsInline
                    className="w-full aspect-video object-cover bg-black"
                  />
                ) : (
                  <img
                    src={resolveMediaUrl(creative.image_url)}
                    alt={creative.headline}
                    className="w-full aspect-square object-cover"
                  />
                )}
                <div className="px-3.5 py-2.5 bg-white border-t border-[#EAEFEA] flex items-center justify-between text-xs">
                  <span className="font-bold text-[#063B23] uppercase">{creative.brand_name}</span>
                  <span className="font-semibold text-[#0A5C36]">{creative.cta_text}</span>
                </div>
              </div>

              {/* Approve / Not Approved Controls */}
              <div className="md:col-span-6 space-y-4">
                <div>
                  <label className="block text-xs font-bold text-[#1C2421] mb-1">
                    Your Name (optional)
                  </label>
                  <input
                    value={reviewerName}
                    onChange={(e) => setReviewerName(e.target.value)}
                    placeholder="e.g. Maya Lin (Brand Team)"
                    className="w-full rounded-lg border border-[#CFD8D0] px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-[#1C2421] mb-1">
                    Feedback Note (optional)
                  </label>
                  <textarea
                    rows={3}
                    value={reviewerNote}
                    onChange={(e) => setReviewerNote(e.target.value)}
                    placeholder="Add quick feedback if rejecting or requesting tweaks..."
                    className="w-full rounded-lg border border-[#CFD8D0] px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3 pt-1">
                  <button
                    onClick={() => submitDecision("approved")}
                    disabled={submitting}
                    className="py-3 px-4 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-sm font-bold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    Approve
                  </button>
                  <button
                    onClick={() => submitDecision("not_approved")}
                    disabled={submitting}
                    className="py-3 px-4 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-bold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60"
                  >
                    <XCircle className="w-4 h-4" />
                    Not Approved
                  </button>
                </div>

                {savedMessage && (
                  <div className="p-3 rounded-xl bg-[#E9F3EC] border border-[#C6DFCE] text-xs font-semibold text-[#063B23]">
                    {savedMessage}
                  </div>
                )}

                {creative.reviewer_note && (
                  <div className="p-3 rounded-xl bg-[#F8F6F0] border border-[#E0E6DF] text-xs text-[#3C4E45]">
                    <div className="text-[10px] font-bold uppercase text-[#5A6C63] mb-0.5">
                      Latest Reviewer Note
                    </div>
                    {creative.reviewer_note}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
