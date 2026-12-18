"use client";

import React, { useState } from "react";
import {
  Bot,
  Check,
  Code2,
  Copy,
  ExternalLink,
  KeyRound,
  Layers,
  Terminal,
} from "lucide-react";
import { API_BASE } from "@/lib/api";
import type { AmazonConnectionStatus, AmazonPushLog, McpToolInfo } from "@/lib/types";

interface ApiExplorerPanelProps {
  amazonStatus: AmazonConnectionStatus | null;
  amazonLogs: AmazonPushLog[];
  mcpTools: McpToolInfo[];
}

export function ApiExplorerPanel({
  amazonStatus,
  amazonLogs,
  mcpTools,
}: ApiExplorerPanelProps) {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const mcpConfigSnippet = `{
  "mcpServers": {
    "adflight": {
      "url": "${API_BASE}/mcp",
      "transport": "http"
    }
  }
}`;

  const snippets = [
    {
      id: "mcp",
      title: "1. Connect Claude / ChatGPT / Cursor to AdFlight MCP",
      code: mcpConfigSnippet,
    },
    {
      id: "mismatches",
      title: "2. Query Keyword-to-Creative CTR Mismatches",
      code: `curl ${API_BASE}/api/v1/performance/mismatches`,
    },
    {
      id: "amazon",
      title: "3. Push Approved Creative to Amazon Ads Campaign",
      code: `curl -X POST ${API_BASE}/api/v1/amazon/publish \\
  -H "Content-Type: application/json" \\
  -d '{"creative_id": "creative-var-b", "campaign_id": "cmp_bottle_school_01", "marketplace": "US", "require_approval": true}'`,
    },
  ];

  function copyCode(id: string, text: string) {
    navigator.clipboard?.writeText(text);
    setCopiedKey(id);
    setTimeout(() => setCopiedKey(null), 1600);
  }

  return (
    <div className="space-y-4">
      {/* OpenAPI & MCP Hero Card */}
      <section className="bg-[#063B23] text-[#F8F6F0] rounded-2xl p-6 border border-[#0A5C36] shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#137A4B] text-white mb-2">
              <Code2 className="w-3.5 h-3.5" /> OpenAPI 3.1 + Model Context Protocol (MCP)
            </div>
            <h2 className="font-[family-name:var(--font-barlow-condensed)] text-2xl font-bold uppercase tracking-wide">
              AdFlight Open API, MCP Server &amp; Amazon Ads Connection
            </h2>
            <p className="text-xs text-[#CBE0D2] mt-1 max-w-2xl">
              Upload creatives, share approval links, connect your AI assistant to{" "}
              <code className="text-white">{API_BASE}/mcp</code> to discuss which keyword clusters
              and creatives are converting, and push approved updates directly to Amazon Ads.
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
              href={`${API_BASE}/mcp/tools`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-white/25 hover:bg-white/10 text-white text-xs font-bold"
            >
              MCP Tools JSON <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left: MCP Tools & Amazon Connection */}
        <section className="lg:col-span-5 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-[#0A5C36]" />
              <h3 className="text-sm font-bold text-[#1C2421]">
                AdFlight MCP Tools ({mcpTools.length})
              </h3>
            </div>
            <span className="text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#0A5C36]/12 text-[#0A5C36]">
              /mcp
            </span>
          </div>

          <div className="space-y-2">
            {mcpTools.map((tool) => (
              <div
                key={tool.name}
                className="rounded-xl bg-white border border-[#E2E8E1] p-2.5 text-xs"
              >
                <div className="font-mono text-[11px] font-bold text-[#063B23]">{tool.name}</div>
                <div className="text-[11px] text-[#53645B] mt-0.5">{tool.description}</div>
              </div>
            ))}
          </div>

          <div className="pt-2 border-t border-[#E2E8E1]">
            <div className="flex items-center justify-between mb-2">
              <span className="flex items-center gap-1.5 text-xs font-bold text-[#1C2421]">
                <KeyRound className="w-3.5 h-3.5 text-[#0A5C36]" />
                Amazon Ads Account
              </span>
              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#F1F5F2] text-[#0A5C36]">
                {amazonStatus?.mode || "sandbox"}
              </span>
            </div>
            <div className="rounded-xl bg-white border border-[#E2E8E1] p-3 text-xs space-y-1.5">
              <div className="flex justify-between">
                <span className="text-[#5B6B63]">Account ID</span>
                <span className="font-mono text-[11px]">
                  {amazonStatus?.account_id || "amzn_acct_everleaf_demo"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#5B6B63]">Total Creative Pushes</span>
                <span className="font-bold text-[#0A5C36]">{amazonStatus?.total_pushes ?? 0}</span>
              </div>
            </div>
          </div>
        </section>

        {/* Right: Quickstart MCP & API Snippets */}
        <section className="lg:col-span-7 bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-[#0A5C36]" />
            <h3 className="text-sm font-bold text-[#1C2421]">MCP &amp; Open API Quickstart</h3>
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

      {/* Amazon Ads Push Audit Log */}
      <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] p-5">
        <div className="flex items-center gap-2 mb-3">
          <Layers className="w-4 h-4 text-[#0A5C36]" />
          <h3 className="text-sm font-bold text-[#1C2421]">
            Recent Amazon Ads Creative Upload Log ({amazonLogs.length})
          </h3>
        </div>
        {amazonLogs.length === 0 ? (
          <div className="text-xs text-[#5E6E66] bg-white border border-[#E2E8E1] rounded-xl p-4">
            No pushes recorded yet. Approve a creative and click <strong>Push to Amazon Ads</strong>{" "}
            (or invoke <code className="font-mono">push_creative_to_amazon_campaign</code> via MCP).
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
                {amazonLogs.map((log) => (
                  <tr key={log.id} className="border-b border-[#EEF2EE]">
                    <td className="py-2.5 pr-4 font-mono text-[#063B23] font-semibold">
                      {log.job_id}
                    </td>
                    <td className="py-2.5 pr-4">{log.campaign_id}</td>
                    <td className="py-2.5 pr-4">{log.marketplace}</td>
                    <td className="py-2.5 pr-4">
                      <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900 font-semibold text-[11px]">
                        {log.status}
                      </span>
                    </td>
                    <td className="py-2.5 text-[#586A61]">{log.is_sandbox ? "Sandbox" : "Live"}</td>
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
