"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ExternalLink,
  MessageSquareText,
  RefreshCw,
} from "lucide-react";
import { AdsLibraryPanel } from "@/components/AdsLibraryPanel";
import { AiStudioPanel } from "@/components/AiStudioPanel";
import { ApiExplorerPanel } from "@/components/ApiExplorerPanel";
import { AssetLibraryPanel } from "@/components/AssetLibraryPanel";
import { DiscussionPanel } from "@/components/DiscussionPanel";
import { Sidebar } from "@/components/Sidebar";
import { SplitTestPanel } from "@/components/SplitTestPanel";
import { API_BASE, api } from "@/lib/api";
import type {
  ActiveTab,
  BrandAsset,
  CreativeThread,
  CreativeVariant,
  DataDoePushLog,
  DataDoeStatus,
  ScrapedAd,
  SplitTest,
  WorkspaceOverview,
} from "@/lib/types";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("overview");
  const [workspace, setWorkspace] = useState<WorkspaceOverview | null>(null);
  const [ads, setAds] = useState<ScrapedAd[]>([]);
  const [assets, setAssets] = useState<BrandAsset[]>([]);
  const [creatives, setCreatives] = useState<CreativeVariant[]>([]);
  const [threads, setThreads] = useState<CreativeThread[]>([]);
  const [splitTests, setSplitTests] = useState<SplitTest[]>([]);
  const [datadoeStatus, setDatadoeStatus] = useState<DataDoeStatus | null>(null);
  const [datadoeLogs, setDatadoeLogs] = useState<DataDoePushLog[]>([]);

  const [selectedReferenceIds, setSelectedReferenceIds] = useState<string[]>([]);
  const [selectedAssetIds, setSelectedAssetIds] = useState<string[]>([]);
  const [focusedCreativeId, setFocusedCreativeId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      setError(null);
      const [ws, adList, assetList, creativeList, threadList, testList, ddStatus, ddLogs] =
        await Promise.all([
          api.getWorkspace(),
          api.listAds(),
          api.listAssets(),
          api.listCreatives(),
          api.listThreads(),
          api.listSplitTests(),
          api.getDataDoeStatus(),
          api.listDataDoeLogs(),
        ]);
      setWorkspace(ws);
      setAds(adList);
      setAssets(assetList);
      setCreatives(creativeList);
      setThreads(threadList);
      setSplitTests(testList);
      setDatadoeStatus(ddStatus);
      setDatadoeLogs(ddLogs);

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

  function handleOpenDiscussion(creative: CreativeVariant) {
    setFocusedCreativeId(creative.id);
    setActiveTab("discussions");
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#F8F6F0]">
      <Sidebar activeTab={activeTab} onSelectTab={setActiveTab} workspace={workspace} />

      <main className="flex-1 min-w-0 flex flex-col">
        {/* Top Utility Bar */}
        <header className="sticky top-0 z-20 bg-[#F8F6F0]/95 backdrop-blur border-b border-[#DCE3DC] px-5 py-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-[family-name:var(--font-barlow-condensed)] text-xl font-bold uppercase tracking-wide text-[#063B23]">
                {workspace?.workspace_name || "Everleaf x Northstar Agency"}
              </h1>
              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                Open Source
              </span>
            </div>
            <p className="text-xs text-[#54645C]">
              Apify Ad Intelligence → Brand/Agency Assets → Pluggable AI Studio → Review &amp; DataDoe Publish
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveTab("discussions")}
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-white border border-[#CFD8D0] hover:border-[#0A5C36] text-[#063B23] cursor-pointer"
            >
              <MessageSquareText className="w-3.5 h-3.5 text-[#0A5C36]" />
              Reviews ({threads.length})
            </button>
            <a
              href={`${API_BASE}/docs`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white"
            >
              Swagger API <ExternalLink className="w-3.5 h-3.5" />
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
            <span>
              {error} — start the FastAPI server with{" "}
              <code className="font-mono bg-rose-100 px-1.5 py-0.5 rounded">
                uvicorn app.main:app --reload
              </code>
              .
            </span>
          </div>
        )}

        {/* Main Workspace Canvas */}
        <div className="p-5 flex-1 space-y-5">
          {activeTab === "overview" && (
            <>
              {/* Top Row matching mockup: 1) Ads Library + 2) Asset Library */}
              <div className="grid grid-cols-1 2xl:grid-cols-12 gap-5">
                <div className="2xl:col-span-7">
                  <AdsLibraryPanel
                    ads={ads}
                    selectedReferenceIds={selectedReferenceIds}
                    onToggleReference={toggleReference}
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

              {/* Bottom Row matching mockup: 3) AI Studio + 4) Split Testing & Results */}
              <div className="grid grid-cols-1 2xl:grid-cols-12 gap-5">
                <div className="2xl:col-span-7">
                  <AiStudioPanel
                    creatives={creatives}
                    ads={ads}
                    assets={assets}
                    selectedReferenceIds={selectedReferenceIds}
                    selectedAssetIds={selectedAssetIds}
                    onToggleReference={toggleReference}
                    onRefresh={loadAll}
                    onOpenDiscussion={handleOpenDiscussion}
                    compact
                  />
                </div>
                <div className="2xl:col-span-5">
                  <SplitTestPanel splitTests={splitTests} onRefresh={loadAll} compact />
                </div>
              </div>
            </>
          )}

          {activeTab === "ads" && (
            <AdsLibraryPanel
              ads={ads}
              selectedReferenceIds={selectedReferenceIds}
              onToggleReference={toggleReference}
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
              onToggleReference={toggleReference}
              onRefresh={loadAll}
              onOpenDiscussion={handleOpenDiscussion}
            />
          )}

          {activeTab === "discussions" && (
            <DiscussionPanel
              threads={threads}
              creatives={creatives}
              focusedCreativeId={focusedCreativeId}
              onRefresh={loadAll}
            />
          )}

          {activeTab === "split-tests" && (
            <SplitTestPanel splitTests={splitTests} onRefresh={loadAll} />
          )}

          {activeTab === "api" && (
            <ApiExplorerPanel datadoeStatus={datadoeStatus} datadoeLogs={datadoeLogs} />
          )}
        </div>
      </main>
    </div>
  );
}
