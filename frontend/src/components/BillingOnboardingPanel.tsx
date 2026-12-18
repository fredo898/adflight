"use client";

import React, { useState } from "react";
import {
  CheckCircle2,
  CreditCard,
  ExternalLink,
  Film,
  Link2,
  Loader2,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  AmazonAccountConnection,
  AmazonConnectStartResponse,
  BillingSummary,
} from "@/lib/types";

interface BillingOnboardingPanelProps {
  billing: BillingSummary | null;
  accounts: AmazonAccountConnection[];
  onRefresh: () => Promise<void>;
}

const REGION_MARKETPLACE: {
  label: string;
  region: "NA" | "EU" | "FE";
  marketplace: "US" | "CA" | "UK" | "DE" | "JP";
}[] = [
  { label: "North America — US", region: "NA", marketplace: "US" },
  { label: "North America — CA", region: "NA", marketplace: "CA" },
  { label: "Europe — UK", region: "EU", marketplace: "UK" },
  { label: "Europe — DE", region: "EU", marketplace: "DE" },
  { label: "Far East — JP", region: "FE", marketplace: "JP" },
];

export function BillingOnboardingPanel({
  billing,
  accounts,
  onRefresh,
}: BillingOnboardingPanelProps) {
  const [brandName, setBrandName] = useState("Northstar Client Brand");
  const [selectedLoc, setSelectedLoc] = useState(0);
  const [provider, setProvider] = useState<"datadoe" | "direct">("datadoe");
  const [pendingSession, setPendingSession] = useState<AmazonConnectStartResponse | null>(null);
  const [connecting, setConnecting] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [topupLoading, setTopupLoading] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  async function handleStartOneClickConnect() {
    if (!brandName.trim()) return;
    setConnecting(true);
    setFeedback(null);
    const loc = REGION_MARKETPLACE[selectedLoc] || REGION_MARKETPLACE[0];
    try {
      const session = await api.startAmazonConnect({
        brand_name: brandName.trim(),
        region: loc.region,
        marketplace: loc.marketplace,
        provider,
      });
      setPendingSession(session);
      setFeedback(
        `Generated 1-click ${session.provider === "datadoe" ? "DataDoe branded approval" : "Direct LwA OAuth"} link for ${brandName.trim()} (${loc.region}/${loc.marketplace}).`
      );
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to start onboarding");
    } finally {
      setConnecting(false);
    }
  }

  async function handleCompleteConnect() {
    if (!pendingSession) return;
    setCompleting(true);
    setFeedback(null);
    const loc = REGION_MARKETPLACE[selectedLoc] || REGION_MARKETPLACE[0];
    try {
      const conn = await api.completeAmazonConnect({
        brand_name: brandName.trim(),
        region: loc.region,
        marketplace: loc.marketplace,
        approval_token: pendingSession.approval_token,
        state: pendingSession.state,
        provider: pendingSession.provider,
      });
      setPendingSession(null);
      setFeedback(
        `Connected "${conn.brand_name}" (Profile ${conn.profile_id} • Brand Entity ${conn.brand_entity_id}) — ready for Sponsored Brands creative sync & publishing.`
      );
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to complete onboarding");
    } finally {
      setCompleting(false);
    }
  }

  async function handleDisconnect(id: string) {
    try {
      await api.disconnectAmazonAccount(id);
      setFeedback("Disconnected Amazon Ads account.");
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Disconnect failed");
    }
  }

  async function handleTopUp(packId: "starter_20" | "growth_50" | "agency_100") {
    setTopupLoading(packId);
    setFeedback(null);
    try {
      const res = await api.topUpTokens(packId);
      setFeedback(
        `Added +${res.tokens_added.toLocaleString()} usage tokens. New balance: ${res.remaining_tokens.toLocaleString()} tokens.`
      );
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Top-up failed");
    } finally {
      setTopupLoading(null);
    }
  }

  return (
    <div className="space-y-5">
      {/* Hero Banner: $1/mo + 80% Margin Usage + 1-Click Connect */}
      <section className="bg-[#063B23] text-[#F8F6F0] rounded-2xl p-6 border border-[#0A5C36] shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white mb-2">
              <Zap className="w-3.5 h-3.5" /> $1/mo Platform Access • 80% Target Margin on Usage
            </div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide">
              1-Button Amazon Ads Onboarding &amp; Usage Metering
            </h2>
            <p className="text-xs text-[#CBE0D2] mt-1 leading-relaxed">
              Clients sign up with one button via <strong>DataDoe branded approval tokens</strong>{" "}
              (no SP-API required) and can swap to Direct Amazon Ads LwA OAuth at scale.{" "}
              <strong className="text-white">
                Usage tokens are charged ONLY for Scraping and Video Asset Production
              </strong>{" "}
              — everything else is included in your $1/mo access.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-2.5 shrink-0">
            <div className="bg-white/10 rounded-xl px-3.5 py-2.5 border border-white/15">
              <div className="text-[10px] uppercase tracking-wider text-[#A8D5BA] font-semibold">
                Base Access
              </div>
              <div className="text-xl font-bold leading-tight mt-0.5">
                ${(billing?.base_plan_monthly_usd ?? 1).toFixed(0)}/mo
              </div>
              <div className="text-[10px] text-[#CBE0D2]">$12/yr recommended</div>
            </div>
            <div className="bg-white/10 rounded-xl px-3.5 py-2.5 border border-white/15">
              <div className="text-[10px] uppercase tracking-wider text-[#A8D5BA] font-semibold">
                Token Balance
              </div>
              <div className="text-xl font-bold leading-tight mt-0.5">
                {(billing?.remaining_tokens ?? 2450).toLocaleString()}
              </div>
              <div className="text-[10px] text-[#CBE0D2]">
                ${(billing?.remaining_value_usd ?? 245).toFixed(2)} value
              </div>
            </div>
            <div className="bg-white/10 rounded-xl px-3.5 py-2.5 border border-white/15">
              <div className="text-[10px] uppercase tracking-wider text-[#A8D5BA] font-semibold">
                Usage Margin
              </div>
              <div className="text-xl font-bold leading-tight mt-0.5 text-emerald-300">
                {(billing?.realized_net_margin_pct ?? 80).toFixed(1)}%
              </div>
              <div className="text-[10px] text-[#CBE0D2]">Target ≥ 80% net</div>
            </div>
          </div>
        </div>
      </section>

      {feedback && (
        <div className="p-3 rounded-xl bg-[#E9F3EC] border border-[#CBE0D2] text-xs text-[#063B23] font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {/* Row 1: One-Button Amazon Ads Onboarding + Connected Accounts */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <section className="xl:col-span-6 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Link2 className="w-4 h-4 text-[#0A5C36]" />
              <h3 className="text-sm font-bold text-[#1C2421]">
                1-Button Client Signup (Connect Amazon Ads)
              </h3>
            </div>
            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900">
              Ads API Only • No SP-API
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-[#4F6057] mb-1">
                Client / Brand Name
              </label>
              <input
                value={brandName}
                onChange={(e) => setBrandName(e.target.value)}
                className="w-full rounded-lg border border-[#CED7D0] bg-white px-3 py-2 text-xs text-[#1C2421]"
                placeholder="e.g., Everleaf Outdoor Gear"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-[#4F6057] mb-1">
                Amazon Region &amp; Marketplace
              </label>
              <select
                value={selectedLoc}
                onChange={(e) => setSelectedLoc(Number(e.target.value))}
                className="w-full rounded-lg border border-[#CED7D0] bg-white px-3 py-2 text-xs text-[#1C2421]"
              >
                {REGION_MARKETPLACE.map((loc, idx) => (
                  <option key={loc.label} value={idx}>
                    {loc.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-[#4F6057] mb-1.5">
              Amazon Ads Connector Adapter (Swap without rewriting your app)
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setProvider("datadoe")}
                className={`p-2.5 rounded-xl border text-left text-xs transition-all cursor-pointer ${
                  provider === "datadoe"
                    ? "bg-[#063B23] text-white border-[#063B23]"
                    : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                }`}
              >
                <div className="font-bold">DataDoe Branded Token</div>
                <div
                  className={`text-[10px] mt-0.5 ${
                    provider === "datadoe" ? "text-[#CBE0D2]" : "text-[#586A61]"
                  }`}
                >
                  Recommended Day 1 (Rivit Rocket pattern)
                </div>
              </button>
              <button
                type="button"
                onClick={() => setProvider("direct")}
                className={`p-2.5 rounded-xl border text-left text-xs transition-all cursor-pointer ${
                  provider === "direct"
                    ? "bg-[#063B23] text-white border-[#063B23]"
                    : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                }`}
              >
                <div className="font-bold">Direct Amazon LwA OAuth</div>
                <div
                  className={`text-[10px] mt-0.5 ${
                    provider === "direct" ? "text-[#CBE0D2]" : "text-[#586A61]"
                  }`}
                >
                  Direct Partner Network app (1,000+ scale)
                </div>
              </button>
            </div>
          </div>

          <button
            type="button"
            onClick={handleStartOneClickConnect}
            disabled={connecting}
            className="w-full py-2.5 px-4 rounded-xl bg-[#0A5C36] hover:bg-[#063B23] text-white text-sm font-bold inline-flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60 shadow-sm"
          >
            {connecting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
            Connect Amazon Ads (1-Click)
          </button>

          {pendingSession && (
            <div className="rounded-xl bg-[#F0F7F2] border border-[#BFD8C8] p-3.5 space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-[#063B23]">
                  Branded Approval Link Ready ({pendingSession.provider.toUpperCase()})
                </span>
                <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-white border border-[#BFD8C8] text-[#063B23]">
                  {pendingSession.approval_token}
                </span>
              </div>
              <p className="text-[11px] text-[#3E5247]">{pendingSession.instructions}</p>
              <div className="font-mono text-[10px] bg-white p-2 rounded border border-[#D7E4DC] break-all text-[#1C2421]">
                {pendingSession.authorization_url}
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={handleCompleteConnect}
                  disabled={completing}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#063B23] hover:bg-[#0A5C36] text-white font-semibold text-xs cursor-pointer"
                >
                  {completing ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <CheckCircle2 className="w-3.5 h-3.5" />
                  )}
                  Complete Approval &amp; Link Account
                </button>
                <a
                  href={pendingSession.authorization_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-[#BFD8C8] text-[#063B23] font-semibold text-xs hover:border-[#0A5C36]"
                >
                  Open Consent Page <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>
          )}
        </section>

        {/* Connected Amazon Accounts */}
        <section className="xl:col-span-6 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#0A5C36]" />
              <h3 className="text-sm font-bold text-[#1C2421]">
                Connected Seller &amp; Brand Accounts ({accounts.length})
              </h3>
            </div>
            <span className="text-[11px] text-[#586A61]">365-day token lifecycle tracked</span>
          </div>

          <div className="space-y-2.5 max-h-[340px] overflow-y-auto pr-1">
            {accounts.map((acc) => (
              <div
                key={acc.id}
                className="rounded-xl bg-white border border-[#DCE3DC] p-3 flex items-start justify-between gap-3"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-[#1C2421]">{acc.brand_name}</span>
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900">
                      {acc.status}
                    </span>
                    <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full bg-[#F2F5F2] text-[#063B23]">
                      {acc.provider} • {acc.region}/{acc.marketplace}
                    </span>
                  </div>
                  <div className="text-[11px] text-[#53645B] font-mono">
                    Profile: {acc.profile_id} · Brand Entity: {acc.brand_entity_id || "Verified"}
                  </div>
                  <div className="text-[10px] text-[#66786E]">
                    Token: <span className="font-mono">{acc.approval_token}</span> · Scope:{" "}
                    {acc.scopes.join(", ")}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleDisconnect(acc.id)}
                  title="Disconnect account"
                  className="p-1.5 rounded-lg text-[#6B7B73] hover:text-rose-700 hover:bg-rose-50 cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Row 2: Strict Metering Rate Card + Prepaid Top-Up Packs */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <section className="xl:col-span-7 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-[#1C2421]">
                Usage Token Rate Card (80%+ Net Gross Margin)
              </h3>
              <p className="text-[11px] text-[#53645B]">
                Tokens are <strong>ONLY</strong> charged for Scraping and Video Asset Production.
                Everything else is 0 tokens.
              </p>
            </div>
            <span className="text-[11px] font-bold px-2.5 py-1 rounded-full bg-[#0A5C36]/10 text-[#063B23]">
              1 Token = ${(billing?.token_unit_price_usd ?? 0.1).toFixed(2)}
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-[#DCE3DC] text-[#52635B]">
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Tokens</th>
                  <th className="py-2 pr-3">Retail</th>
                  <th className="py-2 pr-3">Est. COGS</th>
                  <th className="py-2">Net Margin</th>
                </tr>
              </thead>
              <tbody>
                {(billing?.rate_card || []).map((item) => {
                  const isFree = item.tokens === 0;
                  return (
                    <tr key={item.key} className="border-b border-[#EEF2EE]">
                      <td className="py-2.5 pr-3">
                        <div className="font-semibold text-[#1C2421] flex items-center gap-1.5">
                          {item.category === "scraping" && (
                            <Search className="w-3.5 h-3.5 text-[#0A5C36]" />
                          )}
                          {item.category === "video_asset" && (
                            <Film className="w-3.5 h-3.5 text-[#0A5C36]" />
                          )}
                          {item.label}
                        </div>
                        <div className="text-[10px] text-[#5B6B63]">{item.description}</div>
                      </td>
                      <td className="py-2.5 pr-3 font-bold">
                        {isFree ? (
                          <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900 text-[10px]">
                            0 (Included)
                          </span>
                        ) : (
                          <span className="text-[#063B23]">{item.tokens}</span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {isFree ? "$0.00" : `$${item.retail_usd.toFixed(2)}`}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-[#5B6B63]">
                        ${item.estimated_cogs_usd.toFixed(2)}
                      </td>
                      <td className="py-2.5 font-bold text-[#0A5C36]">
                        {isFree ? "Included" : `${item.net_margin_pct.toFixed(1)}%`}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        {/* Prepaid Usage Packs + Stripe Tip */}
        <section className="xl:col-span-5 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-3">
          <div className="flex items-center gap-2">
            <CreditCard className="w-4 h-4 text-[#0A5C36]" />
            <h3 className="text-sm font-bold text-[#1C2421]">Prepaid Usage Token Packs</h3>
          </div>
          <p className="text-[11px] text-[#53645B] bg-[#F2F6F3] border border-[#DCE7DF] rounded-xl p-2.5">
            {billing?.stripe_billing_note}
          </p>

          <div className="space-y-2.5">
            {(billing?.topup_packs || []).map((pack) => (
              <div
                key={pack.pack_id}
                className="rounded-xl bg-white border border-[#DCE3DC] p-3 flex items-center justify-between gap-3"
              >
                <div>
                  <div className="text-xs font-bold text-[#1C2421]">
                    {pack.label} — ${pack.price_usd.toFixed(0)}
                  </div>
                  <div className="text-[11px] text-[#0A5C36] font-semibold">
                    {pack.tokens.toLocaleString()} tokens · ~{pack.approx_scrapes} scrapes or{" "}
                    {pack.approx_15s_videos} SB videos
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    handleTopUp(pack.pack_id as "starter_20" | "growth_50" | "agency_100")
                  }
                  disabled={topupLoading === pack.pack_id}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#063B23] hover:bg-[#0A5C36] text-white text-xs font-bold cursor-pointer disabled:opacity-60"
                >
                  {topupLoading === pack.pack_id ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Plus className="w-3.5 h-3.5" />
                  )}
                  Add
                </button>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Row 3: Live Usage & Margin Ledger */}
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h3 className="text-sm font-bold text-[#1C2421]">
            Live Usage &amp; Margin Ledger ({billing?.recent_ledger?.length ?? 0})
          </h3>
          <div className="text-xs text-[#4F6057]">
            Billable Usage: <strong>${(billing?.realized_usage_retail_usd ?? 0).toFixed(2)}</strong>{" "}
            · COGS: <strong>${(billing?.realized_usage_cogs_usd ?? 0).toFixed(2)}</strong> · Stripe:{" "}
            <strong>${(billing?.realized_stripe_fees_usd ?? 0).toFixed(2)}</strong>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-[#DCE3DC] text-[#52635B]">
                <th className="py-2 pr-3">Event</th>
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 pr-3">Tokens</th>
                <th className="py-2 pr-3">Retail</th>
                <th className="py-2 pr-3">COGS</th>
                <th className="py-2">Net Margin</th>
              </tr>
            </thead>
            <tbody>
              {(billing?.recent_ledger || []).map((row) => (
                <tr key={row.id} className="border-b border-[#EEF2EE]">
                  <td className="py-2 pr-3 font-medium text-[#1C2421]">{row.action_label}</td>
                  <td className="py-2 pr-3">
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#F1F5F2] text-[#063B23]">
                      {row.action_type.replace("_", " ")}
                    </span>
                  </td>
                  <td
                    className={`py-2 pr-3 font-mono font-bold ${
                      row.tokens_delta > 0
                        ? "text-emerald-700"
                        : row.tokens_delta < 0
                        ? "text-[#063B23]"
                        : "text-[#586A61]"
                    }`}
                  >
                    {row.tokens_delta > 0 ? `+${row.tokens_delta}` : row.tokens_delta}
                  </td>
                  <td className="py-2 pr-3 font-mono">${row.retail_usd.toFixed(2)}</td>
                  <td className="py-2 pr-3 font-mono text-[#5B6B63]">
                    ${row.estimated_cogs_usd.toFixed(2)}
                  </td>
                  <td className="py-2 font-bold text-[#0A5C36]">{row.net_margin_pct.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
