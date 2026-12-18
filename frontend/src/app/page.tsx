"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  CheckSquare,
  ExternalLink,
  Link2,
  RefreshCw,
} from "lucide-react";
import { AdAnalysisModal } from "@/components/AdAnalysisModal";
import { AdsLibraryPanel } from "@/components/AdsLibraryPanel";
import { AiStudioPanel } from "@/components/AiStudioPanel";
import { ApiExplorerPanel } from "@/components/ApiExplorerPanel";
import { AssetLibraryPanel } from "@/components/AssetLibraryPanel";
import { BillingOnboardingPanel } from "@/components/BillingOnboardingPanel";
import { BrandPlaybookPanel } from "@/components/BrandPlaybookPanel";
import { DiscussionPanel } from "@/components/DiscussionPanel";
import { ProjectsHubPanel } from "@/components/ProjectsHubPanel";
import { Sidebar } from "@/components/Sidebar";
import { SplitTestPanel } from "@/components/SplitTestPanel";
import { API_BASE, api } from "@/lib/api";
import type {
  ActiveTab,
  AmazonAccountConnection,
  AmazonConnectionStatus,
  AmazonPushLog,
  BillingSummary,
  BrandAsset,
  CampaignProjectSummary,
  CreativeVariant,
  KeywordMismatchOpportunity,
  KeywordPerformance,
  McpToolInfo,
  SbCampaignAudit,
  ScrapedAd,
  SplitTest,
  WorkspaceOverview,
} from "@/lib/types";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("projects");
  const [workspace, setWorkspace] = useState<WorkspaceOverview | null>(null);
  const [projects, setProjects] = useState<CampaignProjectSummary[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [ads, setAds] = useState<ScrapedAd[]>([]);
  const [assets, setAssets] = useState<BrandAsset[]>([]);
  const [creatives, setCreatives] = useState<CreativeVariant[]>([]);
  const [splitTests, setSplitTests] = useState<SplitTest[]>([]);
  const [sbStructure, setSbStructure] = useState<SbCampaignAudit[]>([]);
  const [keywordPerformance, setKeywordPerformance] = useState<KeywordPerformance[]>([]);
  const [keywordMismatches, setKeywordMismatches] = useState<KeywordMismatchOpportunity[]>([]);
  const [amazonStatus, setAmazonStatus] = useState<AmazonConnectionStatus | null>(null);
  const [amazonAccounts, setAmazonAccounts] = useState<AmazonAccountConnection[]>([]);
  const [amazonLogs, setAmazonLogs] = useState<AmazonPushLog[]>([]);
  const [billingSummary, setBillingSummary] = useState<BillingSummary | null>(null);
  const [mcpTools, setMcpTools] = useState<McpToolInfo[]>([]);

  const [selectedReferenceIds, setSelectedReferenceIds] = useState<string[]>([]);
  const [selectedAssetIds, setSelectedAssetIds] = useState<string[]>([]);
  const [inspectedAd, setInspectedAd] = useState<ScrapedAd | null>(null);
  const [prefillPrompt, setPrefillPrompt] = useState<string | null>(null);
  const [prefillAdType, setPrefillAdType] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      setError(null);
      const [
        ws,
        projList,
        adList,
        assetList,
        creativeList,
        testList,
        sbAudit,
        kwPerf,
        kwMis,
        amznStatus,
        amznAccts,
        amznLogs,
        billing,
        mcp,
      ] = await Promise.all([
        api.getWorkspace(),
        api.listProjects(),
        api.listAds(),
        api.listAssets(),
        api.listCreatives(),
        api.listSplitTests(),
        api.getSbStructure(),
        api.listKeywordPerformance(),
        api.listKeywordMismatches(),
        api.getAmazonStatus(),
        api.listAmazonAccounts(),
        api.listAmazonLogs(),
        api.getBillingSummary(),
        api.listMcpTools(),
      ]);
      setWorkspace(ws);
      setProjects(projList);
      setAds(adList);
      setAssets(assetList);
      setCreatives(creativeList);
      setSplitTests(testList);
      setSbStructure(sbAudit);
      setKeywordPerformance(kwPerf);
      setKeywordMismatches(kwMis);
      setAmazonStatus(amznStatus);
      setAmazonAccounts(amznAccts);
      setAmazonLogs(amznLogs);
      setBillingSummary(billing);
      setMcpTools(mcp.tools || []);

      setSelectedReferenceIds((prev) =>
        prev.length > 0 ? prev : adList.slice(0, 2).map((a) => a.id)
      );
      setSelectedAssetIds((prev) =>
        prev.length > 0 ? prev : assetList.slice(0, 2).map((a) => a.id)
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? `Unable to reach AdFlight API at ${API_BASE}: ${err.message}`
          : "Unable to connect to backend API."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  function toggleReference(id: string) {
    setSelectedReferenceIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  function toggleAsset(id: string) {
    setSelectedAssetIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  function handleCreateFromMismatch(brief: string) {
    setPrefillPrompt(brief);
    setPrefillAdType("Sponsored Brand");
    setActiveTab("studio");
  }

  function handleGenerateUpgradeFromAd(
    ad: ScrapedAd,
    brief: string,
    targetFormat: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video",
    matchedAssetIds?: string[]
  ) {
    setSelectedReferenceIds((prev) => (prev.includes(ad.id) ? prev : [ad.id, ...prev]));
    if (matchedAssetIds && matchedAssetIds.length > 0) {
      setSelectedAssetIds(matchedAssetIds);
    }
    setPrefillPrompt(brief);
    setPrefillAdType(targetFormat);
    setActiveTab("studio");
  }

  function handleLaunchStudioFromPlaybook(
    brief: string,
    targetFormat: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video",
    referenceAdIds: string[]
  ) {
    if (referenceAdIds.length > 0) {
      setSelectedReferenceIds(referenceAdIds);
    }
    setPrefillPrompt(brief);
    setPrefillAdType(targetFormat);
    setActiveTab("studio");
  }

  const pendingCount = creatives.filter((c) => c.approval_status === "pending").length;

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#F8F6F0]">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        workspace={workspace}
        projects={projects}
        activeProjectId={activeProjectId}
        onSelectProject={setActiveProjectId}
      />

      <main className="flex-1 min-w-0 flex flex-col">
        {/* Top Utility Bar */}
        <header className="sticky top-0 z-20 bg-[#F8F6F0]/95 backdrop-blur border-b border-[#DCE3DC] px-5 py-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-[family-name:var(--font-barlow-condensed)] text-xl font-bold uppercase tracking-wide text-[#063B23]">
                {workspace?.workspace_name || "Everleaf x Northstar Agency"}
              </h1>
              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                MCP + Open API
              </span>
            </div>
            <p className="text-xs text-[#54645C]">
              Live Ad Discovery → Asset Hub → AI Studio → Shareable Approvals → Amazon Ads Push
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveTab("billing")}
              className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-lg bg-[#137A4B] hover:bg-[#063B23] text-white cursor-pointer"
            >
              <Link2 className="w-3.5 h-3.5" />
              Connect Amazon Ads ({amazonAccounts.length})
            </button>
            <button
              onClick={() => setActiveTab("discussions")}
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-white border border-[#CFD8D0] hover:border-[#0A5C36] text-[#063B23] cursor-pointer"
            >
              <CheckSquare className="w-3.5 h-3.5 text-[#0A5C36]" />
              Approvals ({pendingCount} pending)
            </button>
            <a
              href={`${API_BASE}/docs`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white"
            >
              Open API <ExternalLink className="w-3.5 h-3.5" />
            </a>
            <button
              onClick={loadAll}
              title="Refresh workspace"
              className="p-1.5 rounded-lg bg-white border border-[#CFD8D0] hover:border-[#0A5C36] text-[#063B23] cursor-pointer"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </header>

        {/* Error Banner */}
        {error && (
          <div className="mx-5 mt-4 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-900 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Main Workspace Canvas */}
        <div className="p-5 flex-1 space-y-5">
          {activeTab === "projects" && (
            <ProjectsHubPanel
              projects={projects}
              allAssets={assets}
              activeProjectId={activeProjectId}
              onSelectProject={setActiveProjectId}
              onInspectAd={setInspectedAd}
              onRefreshAll={loadAll}
            />
          )}

          {activeTab === "overview" && (
            <>
              <BrandPlaybookPanel
                ads={ads}
                onRefresh={loadAll}
                onInspectAd={setInspectedAd}
                onLaunchStudio={handleLaunchStudioFromPlaybook}
                onOpenApprovals={() => setActiveTab("discussions")}
              />

              <div className="grid grid-cols-1 2xl:grid-cols-12 gap-5">
                <div className="2xl:col-span-7">
                  <AdsLibraryPanel
                    ads={ads}
                    selectedReferenceIds={selectedReferenceIds}
                    onToggleReference={toggleReference}
                    onInspectAd={setInspectedAd}
                    onRefresh={loadAll}
                    compact
                    onExpand={() => setActiveTab("ads")}
                  />
                </div>
                <div className="2xl:col-span-5">
                  <AssetLibraryPanel
                    assets={assets}
                    selectedAssetIds={selectedAssetIds}
                    onToggleAsset={toggleAsset}
                    onRefresh={loadAll}
                    compact
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 2xl:grid-cols-12 gap-5">
                <div className="2xl:col-span-7">
                  <AiStudioPanel
                    creatives={creatives}
                    ads={ads}
                    assets={assets}
                    selectedReferenceIds={selectedReferenceIds}
                    selectedAssetIds={selectedAssetIds}
                    prefillPrompt={prefillPrompt}
                    prefillAdType={prefillAdType}
                    onToggleReference={toggleReference}
                    onRefresh={loadAll}
                    onOpenDiscussion={() => setActiveTab("discussions")}
                    compact
                  />
                </div>
                <div className="2xl:col-span-5">
                  <SplitTestPanel
                    splitTests={splitTests}
                    creatives={creatives}
                    sbStructure={sbStructure}
                    keywordPerformance={keywordPerformance}
                    keywordMismatches={keywordMismatches}
                    onRefresh={loadAll}
                    onCreateFromMismatch={handleCreateFromMismatch}
                    compact
                  />
                </div>
              </div>
            </>
          )}

          {activeTab === "ads" && (
            <AdsLibraryPanel
              ads={ads}
              selectedReferenceIds={selectedReferenceIds}
              onToggleReference={toggleReference}
              onInspectAd={setInspectedAd}
              onRefresh={loadAll}
            />
          )}

          {activeTab === "assets" && (
            <AssetLibraryPanel
              assets={assets}
              selectedAssetIds={selectedAssetIds}
              onToggleAsset={toggleAsset}
              onRefresh={loadAll}
            />
          )}

          {activeTab === "studio" && (
            <AiStudioPanel
              creatives={creatives}
              ads={ads}
              assets={assets}
              selectedReferenceIds={selectedReferenceIds}
              selectedAssetIds={selectedAssetIds}
              prefillPrompt={prefillPrompt}
              prefillAdType={prefillAdType}
              onToggleReference={toggleReference}
              onRefresh={loadAll}
              onOpenDiscussion={() => setActiveTab("discussions")}
            />
          )}

          {activeTab === "discussions" && (
            <DiscussionPanel creatives={creatives} onRefresh={loadAll} />
          )}

          {activeTab === "split-tests" && (
            <SplitTestPanel
              splitTests={splitTests}
              creatives={creatives}
              sbStructure={sbStructure}
              keywordPerformance={keywordPerformance}
              keywordMismatches={keywordMismatches}
              onRefresh={loadAll}
              onCreateFromMismatch={handleCreateFromMismatch}
            />
          )}

          {activeTab === "billing" && (
            <BillingOnboardingPanel
              billing={billingSummary}
              accounts={amazonAccounts}
              onRefresh={loadAll}
            />
          )}

          {activeTab === "api" && (
            <ApiExplorerPanel
              amazonStatus={amazonStatus}
              amazonLogs={amazonLogs}
              mcpTools={mcpTools}
            />
          )}
        </div>
      </main>

      <AdAnalysisModal
        ad={inspectedAd}
        assets={assets}
        onClose={() => setInspectedAd(null)}
        onGenerateUpgrade={handleGenerateUpgradeFromAd}
      />
    </div>
  );
}
