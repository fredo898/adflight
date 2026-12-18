"use client";

import React from "react";
import {
  BarChart3,
  BookOpen,
  CheckSquare,
  Code2,
  CreditCard,
  FolderKanban,
  LayoutGrid,
  Rocket,
  Sparkles,
  Sprout,
} from "lucide-react";
import type { ActiveTab, CampaignProjectSummary, WorkspaceOverview } from "@/lib/types";
import { BiplaneLogo } from "./BiplaneLogo";

interface SidebarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  workspace: WorkspaceOverview | null;
  projects?: CampaignProjectSummary[];
  activeProjectId?: string | null;
  onSelectProject?: (projectId: string | null) => void;
}

const NAV_ITEMS: {
  id: ActiveTab;
  label: string;
  badgeKey?: keyof WorkspaceOverview["counts"];
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  { id: "projects", label: "Projects Hub", badgeKey: "projects", icon: Rocket },
  { id: "overview", label: "Global Command Center", icon: LayoutGrid },
  { id: "ads", label: "All Ads Library", badgeKey: "ads", icon: BookOpen },
  { id: "assets", label: "All Brand Assets", badgeKey: "assets", icon: FolderKanban },
  { id: "studio", label: "AI Studio", badgeKey: "creatives", icon: Sparkles },
  { id: "discussions", label: "Approvals & Links", badgeKey: "creatives", icon: CheckSquare },
  { id: "split-tests", label: "Keywords & SB Tests", badgeKey: "keywords", icon: BarChart3 },
  { id: "billing", label: "$1/mo & Connect", badgeKey: "connected_accounts", icon: CreditCard },
  { id: "api", label: "Open API & MCP", icon: Code2 },
];

export function Sidebar({
  activeTab,
  onSelectTab,
  workspace,
  projects = [],
  activeProjectId = null,
  onSelectProject,
}: SidebarProps) {
  return (
    <aside className="w-full lg:w-64 shrink-0 bg-[#063B23] text-[#F8F6F0] flex flex-col justify-between border-r border-[#0A5C36]/60">
      <div>
        {/* Brand Emblem */}
        <div className="px-5 pt-5 pb-4 border-b border-white/10">
          <div className="flex flex-col items-center text-center">
            <BiplaneLogo className="w-40 h-20 -mt-1" />
            <div className="font-[family-name:var(--font-barlow-condensed)] tracking-wide text-xl font-bold leading-none mt-1">
              AMAZON SPONSORED ADS
            </div>
            <div className="text-[10px] tracking-[0.22em] text-[#A8D5BA] uppercase mt-1 font-semibold">
              — CREATIVE PLATFORM —
            </div>
          </div>
        </div>

        {/* Project Switcher Dropdown */}
        {onSelectProject && (
          <div className="px-3 pt-3 pb-1">
            <label className="block text-[10px] font-bold uppercase tracking-wider text-[#A8D5BA] px-1 mb-1">
              Active Brand Project
            </label>
            <select
              value={activeProjectId || ""}
              onChange={(e) => {
                const val = e.target.value || null;
                onSelectProject(val);
                onSelectTab("projects");
              }}
              className="w-full rounded-lg bg-[#0A5C36] border border-[#137A4B] text-[#F8F6F0] px-2.5 py-2 text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-[#A8D5BA] cursor-pointer"
            >
              <option value="">All Projects (Projects Hub)</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} (Stage {p.current_stage}/6)
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Navigation */}
        <nav className="px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            const count = item.badgeKey ? workspace?.counts[item.badgeKey] : undefined;
            return (
              <button
                key={item.id}
                onClick={() => onSelectTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all cursor-pointer ${
                  active
                    ? "bg-[#137A4B] text-[#F8F6F0] shadow-sm"
                    : "text-[#D7E6DC] hover:bg-[#0A5C36]/80 hover:text-white"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </span>
                {typeof count === "number" && (
                  <span
                    className={`text-[11px] px-2 py-0.5 rounded-full font-semibold ${
                      active
                        ? "bg-[#063B23]/70 text-[#F8F6F0]"
                        : "bg-white/10 text-[#C8DDD0]"
                    }`}
                  >
                    {count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Usage Token Balance Card ($1/mo Base + Scraping & Video Tokens Only) */}
      <div className="p-4">
        <div className="bg-[#F8F6F0] text-[#1C2421] rounded-xl p-4 shadow-md border border-[#D9DFD7]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#063B23]">
              Usage Tokens
            </span>
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#0A5C36]/10 text-[#0A5C36]">
              $1/mo Base
            </span>
          </div>
          <div className="flex items-center gap-3 mt-3">
            <div className="w-11 h-11 rounded-full bg-[#0A5C36]/12 border border-[#0A5C36]/25 flex items-center justify-center shrink-0">
              <Sprout className="w-6 h-6 text-[#0A5C36]" />
            </div>
            <div>
              <div className="text-2xl font-bold leading-none text-[#1C2421]">
                {(workspace?.ai_credits ?? 2450).toLocaleString()}
              </div>
              <div className="text-[11px] text-[#4C5C54] mt-0.5">
                Scraping &amp; Video only
              </div>
            </div>
          </div>
          <button
            onClick={() => onSelectTab("billing")}
            className="mt-3.5 w-full py-2 px-3 rounded-lg border border-[#0A5C36]/30 bg-white hover:bg-[#0A5C36] hover:text-white text-[#063B23] text-xs font-semibold transition-colors cursor-pointer"
          >
            Connect Amazon Ads &amp; Top Up
          </button>
        </div>

        <div className="mt-3 px-1 flex items-center justify-between text-[11px] text-[#A8D5BA]/80">
          <span>Ads: {workspace?.counts?.connected_accounts ?? 1} connected</span>
          <span>MCP + MP4 Ready</span>
        </div>
      </div>
    </aside>
  );
}
