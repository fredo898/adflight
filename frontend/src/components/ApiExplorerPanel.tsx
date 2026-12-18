"use client";

import React, { useState } from "react";
import {
  Check,
  Code2,
  Copy,
  ExternalLink,
  KeyRound,
  Layers,
  Terminal,
} from "lucide-react";
import { API_BASE } from "@/lib/api";
import type { DataDoePushLog, DataDoeStatus } from "@/lib/types";

interface ApiExplorerPanelProps {
  datadoeStatus: DataDoeStatus | null;
  datadoeLogs: DataDoePushLog[];
}

export function ApiExplorerPanel({ datadoeStatus, datadoeLogs }: ApiExplorerPanelProps) {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const snippets = [
    {
      id: "scrape",
      title: "1. Trigger Apify Amazon Ad Search & Cleaner",
      code: `curl -X POST ${API_BASE}/api/v1/ads/scrape \\
  -H "Content-Type: application/json" \\
  -d '{"search_keyword": "eco hiking backpack", "marketplace": "US", "max_items": 5}'`,
    },
    {
      id: "generate",
      title: "2. Generate Sponsored Brand Creatives (Pluggable AI)",
      code: `curl -X POST ${API_BASE}/api/v1/studio/generate \\
  -H "Content-Type: application/json" \\
  -d '{"prompt": "Rugged eco backpack lifestyle Sponsored Brand ad", "brand_name": "Everleaf Outdoor Gear", "provider": "mock", "num_variants": 2}'`,
    },
    {
      id: "datadoe",
      title: "3. Push Approved Creative to Amazon via DataDoe",
      code: `curl -X POST ${API_BASE}/api/v1/datadoe/publish \\
  -H "Content-Type: application/json" \\
  -d '{"creative_id": "creative-var-b", "campaign_id": "dd_cmp_everleaf_sb_01", "marketplace": "US", "require_approval": true}'`,
    },
  ];

  function copyCode(id: string, text: string) {
    navigator.clipboard?.writeText(text);
    setCopiedKey(id);
    setTimeout(() => setCopiedKey(null), 1600);
  }

  return (
    <div className="space-y-4">
      {/* OpenAPI Hero Card */}
      <section className="bg-[#063B23] text-[#F8F6F0] rounded-2xl p-6 border border-[#0A5C36] shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white mb-2">
              <Code2 className="w-3.5 h-3.5" /> OpenAPI 3.1 Specification
            </div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide">
              AdFlight Open REST API &amp; DataDoe Connector
            </h2>
            <p className="text-xs text-[#CBE0D2] mt-1 max-w-2xl">
              Every module — Apify ad ingestion, brand asset uploads, pluggable AI generation,
              Brand/Agency creative threads, and DataDoe publishing — is exposed as a clean,
              self-documented REST endpoint exported to <code className="text-white">docs/openapi.json</code>.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <a
              href={`${API_BASE}/docs`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#F8F6F0] text-[#063B23] hover:bg-white text-xs font-bold"
            >
              Swagger UI <ExternalLink className="w-3.5 h-3.5" />
            </a>
            <a
              href={`${API_BASE}/redoc`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#137A4B] hover:bg-[#0A5C36] text-white text-xs font-bold"
            >
              ReDoc <ExternalLink className="w-3.5 h-3.5" />
            </a>
            <a
              href={`${API_BASE}/openapi.json`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-white/25 hover:bg-white/10 text-white text-xs font-bold"
            >
              openapi.json <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* DataDoe Delegation Status */}
        <section className="lg:col-span-5 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-[#0A5C36]" />
              <h3 className="text-sm font-bold text-[#1C2421]">
                DataDoe Amazon Ads Delegation
              </h3>
            </div>
            <span className="text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#0A5C36]/12 text-[#0A5C36]">
              {datadoeStatus?.mode || "mock"} mode
            </span>
          </div>

          <p className="text-xs text-[#4C5C54] leading-relaxed">
            Amazon Ads API OAuth &amp; profile management are handled by <strong>DataDoe</strong>.
            AdFlight only sends approved creative packages to DataDoe and reads A/B campaign
            metrics back — keeping Amazon credentials isolated from the creative workspace.
          </p>

          <div className="rounded-xl bg-white border border-[#E2E8E1] p-3 text-xs space-y-2">
            <div className="flex justify-between">
              <span className="text-[#5B6B63]">Endpoint Base</span>
              <span className="font-mono text-[11px] text-[#063B23]">
                {datadoeStatus?.api_url || "https://api.datadoe.io/v1"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#5B6B63]">Account ID</span>
              <span className="font-mono text-[11px]">
                {datadoeStatus?.account_id || "dd_acct_everleaf_demo"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#5B6B63]">Total Creative Pushes</span>
              <span className="font-bold text-[#0A5C36]">{datadoeStatus?.total_pushes ?? 0}</span>
            </div>
          </div>

          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-[#4C5C54] mb-1.5">
              Delegated Amazon Scopes Required
            </div>
            <ul className="space-y-1.5">
              {(datadoeStatus?.delegated_amazon_scopes || []).map((scope) => (
                <li
                  key={scope}
                  className="text-[11px] font-mono bg-[#F2F6F3] border border-[#DCE6DF] text-[#063B23] px-2.5 py-1.5 rounded-lg"
                >
                  {scope}
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Quickstart cURL Snippets */}
        <section className="lg:col-span-7 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-[#0A5C36]" />
            <h3 className="text-sm font-bold text-[#1C2421]">Open API Quickstart Examples</h3>
          </div>

          {snippets.map((s) => (
            <div key={s.id} className="rounded-xl border border-[#DCE3DC] overflow-hidden">
              <div className="bg-[#F2F5F2] px-3 py-1.5 flex items-center justify-between text-xs font-semibold text-[#1C2421]">
                <span>{s.title}</span>
                <button
                  onClick={() => copyCode(s.id, s.code)}
                  className="inline-flex items-center gap-1 text-[11px] text-[#0A5C36] hover:underline cursor-pointer"
                >
                  {copiedKey === s.id ? (
                    <>
                      <Check className="w-3 h-3" /> Copied
                    </>
                  ) : (
                    <>
                      <Copy className="w-3 h-3" /> Copy
                    </>
                  )}
                </button>
              </div>
              <pre className="p-3 bg-[#1C2421] text-[#E6F2EA] text-[11px] overflow-x-auto leading-relaxed">
                {s.code}
              </pre>
            </div>
          ))}
        </section>
      </div>

      {/* DataDoe Audit Log */}
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5">
        <div className="flex items-center gap-2 mb-3">
          <Layers className="w-4 h-4 text-[#0A5C36]" />
          <h3 className="text-sm font-bold text-[#1C2421]">
            Recent DataDoe Creative Upload Audit Log ({datadoeLogs.length})
          </h3>
        </div>
        {datadoeLogs.length === 0 ? (
          <div className="text-xs text-[#5E6E66] bg-white border border-[#E2E8E1] rounded-xl p-4">
            No pushes recorded yet. Click <strong>Push DataDoe</strong> on any creative in AI Studio
            or Creative Reviews to inspect the live payload &amp; job response here.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-[#DCE3DC] text-[#52635B]">
                  <th className="py-2 pr-4">Job ID</th>
                  <th className="py-2 pr-4">Campaign</th>
                  <th className="py-2 pr-4">Marketplace</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2">Mode</th>
                </tr>
              </thead>
              <tbody>
                {datadoeLogs.map((log) => (
                  <tr key={log.id} className="border-b border-[#EEF2EE]">
                    <td className="py-2.5 pr-4 font-mono text-[#063B23] font-semibold">
                      {log.datadoe_job_id}
                    </td>
                    <td className="py-2.5 pr-4">{log.campaign_id}</td>
                    <td className="py-2.5 pr-4">{log.marketplace}</td>
                    <td className="py-2.5 pr-4">
                      <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900 font-semibold text-[11px]">
                        {log.status}
                      </span>
                    </td>
                    <td className="py-2.5 text-[#586A61]">{log.is_mock ? "Sandbox" : "Live"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
