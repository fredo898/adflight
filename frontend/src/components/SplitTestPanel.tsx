"use client";

import React, { useState } from "react";
import {
  BarChart3,
  Bot,
  Loader2,
  RefreshCw,
  Send,
  Sparkles,
  Trophy,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { SplitTest, StrategistResponse } from "@/lib/types";

interface SplitTestPanelProps {
  splitTests: SplitTest[];
  onRefresh: () => Promise<void>;
  compact?: boolean;
}

export function SplitTestPanel({
  splitTests,
  onRefresh,
  compact = false,
}: SplitTestPanelProps) {
  const test = splitTests[0] || null;
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [strategistReply, setStrategistReply] = useState<StrategistResponse | null>(null);

  if (!test) {
    return (
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-6 text-sm text-[#586A61]">
        No active split tests yet. Generate two variants in AI Studio to launch a test.
      </section>
    );
  }

  async function handleSyncDataDoe() {
    if (!test) return;
    setSyncing(true);
    try {
      await api.syncSplitTest(test.id);
      await onRefresh();
    } finally {
      setSyncing(false);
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

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden flex flex-col">
      {/* Header matching mockup */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-4 py-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BarChart3 className="w-4 h-4 text-[#A8D5BA]" />
          <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg tracking-wide font-bold uppercase">
            4) Split Testing &amp; Results
          </h2>
          <span className="text-[11px] bg-white/10 text-[#C8DDD0] px-2 py-0.5 rounded-full">
            DataDoe Synced
          </span>
        </div>
        <button
          onClick={handleSyncDataDoe}
          disabled={syncing}
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white transition-colors cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${syncing ? "animate-spin" : ""}`} />
          Sync Metrics
        </button>
      </div>

      <div className="p-4 grid grid-cols-1 xl:grid-cols-12 gap-4 flex-1">
        {/* Left: Variant A vs Variant B comparison */}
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

                {/* Metrics Row matching mockup */}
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

          {/* Winner & Confidence Bar matching mockup */}
          <div className="rounded-xl bg-[#F1F5F2] border border-[#CFE0D4] px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-[#063B23]">
              Winner: {winnerIsB ? "Variant B" : "Variant A"}
            </span>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-[#3C4F45]">
                Confidence Level: {test.confidence_level}%
              </span>
              <div className="w-20 h-2 rounded-full bg-white overflow-hidden border border-[#C7D7CC]">
                <div
                  className="h-full bg-[#0A5C36]"
                  style={{ width: `${test.confidence_level}%` }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Right: AI Strategist Chat Box matching mockup */}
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
                {strategistReply?.provider_used?.toUpperCase() || "READY"}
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
                        Key Lift Drivers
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
                  Variant B is outperforming Variant A with higher CTR ({test.variant_b.ctr}%), CVR (
                  {test.variant_b.cvr}%), and ROAS ({test.variant_b.roas}x). Would you like me to
                  analyze the creative elements driving the difference or recommend next tests?
                </div>
              )}

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => handleAsk("Analyze the creative elements driving Variant B lift")}
                  className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-[#EEF4F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] transition-colors cursor-pointer"
                >
                  Analyze Lift Drivers
                </button>
                <button
                  type="button"
                  onClick={() => handleAsk("Recommend next 3 creative split tests")}
                  className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-[#EEF4F0] hover:bg-[#0A5C36] hover:text-white text-[#063B23] transition-colors cursor-pointer"
                >
                  Recommend Next Tests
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
                placeholder="Ask AI Strategist..."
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
              AI responses are suggestions, not guarantees.
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}
