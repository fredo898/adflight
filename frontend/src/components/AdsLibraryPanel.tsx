"use client";

import React, { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Filter,
  Loader2,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Star,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { ScrapedAd } from "@/lib/types";

interface AdsLibraryPanelProps {
  ads: ScrapedAd[];
  selectedReferenceIds: string[];
  onToggleReference: (id: string) => void;
  onRefresh: () => Promise<void>;
  compact?: boolean;
  onExpand?: () => void;
}

const AD_TYPES = ["All", "Sponsored Brand", "Sponsored Display", "Sponsored Products"];

export function AdsLibraryPanel({
  ads,
  selectedReferenceIds,
  onToggleReference,
  onRefresh,
  compact = false,
  onExpand,
}: AdsLibraryPanelProps) {
  const [activeType, setActiveType] = useState<string>("All");
  const [searchText, setSearchText] = useState("");
  const [scrapeKeyword, setScrapeKeyword] = useState("insulated travel water bottle");
  const [marketplace, setMarketplace] = useState("US");
  const [scraping, setScraping] = useState(false);
  const [scrapeMessage, setScrapeMessage] = useState<string | null>(null);
  const [showScrapeForm, setShowScrapeForm] = useState(false);

  const filteredAds = ads.filter((ad) => {
    const matchesType = activeType === "All" || ad.ad_type === activeType;
    const matchesSearch =
      !searchText.trim() ||
      ad.headline.toLowerCase().includes(searchText.toLowerCase()) ||
      ad.brand_name.toLowerCase().includes(searchText.toLowerCase()) ||
      ad.search_keyword.toLowerCase().includes(searchText.toLowerCase());
    return matchesType && matchesSearch;
  });

  const visibleAds = compact ? filteredAds.slice(0, 3) : filteredAds;

  async function handlePullAds(e: React.FormEvent) {
    e.preventDefault();
    if (!scrapeKeyword.trim()) return;
    setScraping(true);
    setScrapeMessage(null);
    try {
      const res = await api.runAdSearch({
        search_keyword: scrapeKeyword.trim(),
        marketplace,
        max_items: 6,
        use_live_apify: true,
      });
      setScrapeMessage(
        `Live Amazon sync (${res.mode === "live_search" ? "Live" : "Demo"}): cleaned & added ${res.cleaned_inserted_count} ads (${res.duplicates_skipped} duplicates skipped).`
      );
      await onRefresh();
    } catch (err) {
      setScrapeMessage(err instanceof Error ? err.message : "Search sync failed");
    } finally {
      setScraping(false);
    }
  }

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden flex flex-col">
      {/* Forest Green Header Bar */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-4 py-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-[#A8D5BA]" />
          <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg tracking-wide font-bold uppercase">
            1) Ads Library
          </h2>
          <span className="text-[11px] bg-white/10 text-[#C8DDD0] px-2 py-0.5 rounded-full">
            Live Ad Discovery
          </span>
        </div>
        <button
          onClick={() => setShowScrapeForm((v) => !v)}
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white transition-colors cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${scraping ? "animate-spin" : ""}`} />
          Pull Amazon Search
        </button>
      </div>

      {/* Expandable Search Discovery Drawer */}
      {showScrapeForm && (
        <form
          onSubmit={handlePullAds}
          className="bg-[#F2EFE7] border-b border-[#D9DFD7] px-4 py-3 flex flex-wrap items-center gap-2.5"
        >
          <div className="flex-1 min-w-[200px]">
            <input
              type="text"
              value={scrapeKeyword}
              onChange={(e) => setScrapeKeyword(e.target.value)}
              placeholder="Amazon search keyword (e.g. school water bottle)"
              className="w-full px-3 py-1.5 text-sm rounded-lg border border-[#C6D1C8] bg-white focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
            />
          </div>
          <select
            value={marketplace}
            onChange={(e) => setMarketplace(e.target.value)}
            className="px-2.5 py-1.5 text-sm rounded-lg border border-[#C6D1C8] bg-white"
          >
            <option value="US">US</option>
            <option value="UK">UK</option>
            <option value="DE">DE</option>
            <option value="CA">CA</option>
          </select>
          <button
            type="submit"
            disabled={scraping}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#0A5C36] hover:bg-[#063B23] text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
          >
            {scraping ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            {scraping ? "Pulling Live Amazon..." : "Pull & Clean Ads"}
          </button>
          {scrapeMessage && (
            <div className="w-full text-xs text-[#0A5C36] font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
              {scrapeMessage}
            </div>
          )}
        </form>
      )}

      {/* Filter pills & search */}
      <div className="px-4 pt-3 pb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {AD_TYPES.map((type) => {
            const active = activeType === type;
            return (
              <button
                key={type}
                onClick={() => setActiveType(type)}
                className={`px-3 py-1 rounded-full text-xs font-semibold transition-all cursor-pointer border ${
                  active
                    ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                    : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                }`}
              >
                {type}
              </button>
            );
          })}
        </div>
        {!compact && (
          <div className="relative min-w-[200px]">
            <Search className="w-3.5 h-3.5 text-[#5D6D65] absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Filter brand or keyword..."
              className="w-full pl-8 pr-3 py-1 text-xs rounded-full border border-[#D3DBD4] bg-white focus:outline-none focus:ring-1 focus:ring-[#0A5C36]"
            />
          </div>
        )}
      </div>

      {/* Ad Cards Grid */}
      <div
        className={`p-4 pt-2 grid gap-3 ${
          compact ? "grid-cols-1 md:grid-cols-3" : "grid-cols-1 sm:grid-cols-2 xl:grid-cols-3"
        }`}
      >
        {visibleAds.map((ad) => {
          const isRef = selectedReferenceIds.includes(ad.id);
          return (
            <div
              key={ad.id}
              className={`group rounded-xl border bg-white p-3 flex flex-col justify-between transition-all ${
                isRef
                  ? "border-[#0A5C36] ring-2 ring-[#0A5C36]/20"
                  : "border-[#DCE3DC] hover:border-[#137A4B]/60"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full bg-[#0A5C36] text-white">
                    {ad.ad_type}
                  </span>
                  <span className="text-[10px] font-semibold text-[#4E6157] flex items-center gap-0.5">
                    <Filter className="w-3 h-3" /> Q:{ad.quality_score}
                  </span>
                </div>

                <div className="grid grid-cols-12 gap-2.5 items-center">
                  <div className="col-span-7">
                    <h3 className="text-sm font-bold leading-snug text-[#1C2421] line-clamp-2">
                      {ad.headline}
                    </h3>
                    <p className="text-[11px] text-[#516058] mt-1 line-clamp-2">
                      {ad.subheadline}
                    </p>
                  </div>
                  <div className="col-span-5">
                    <img
                      src={resolveMediaUrl(ad.image_url)}
                      alt={ad.headline}
                      className="w-full aspect-square object-cover rounded-lg border border-[#E5EAE5]"
                    />
                  </div>
                </div>
              </div>

              <div className="mt-3 pt-2.5 border-t border-[#ECEFE9] flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-[11px] font-bold text-[#063B23] truncate uppercase tracking-tight">
                    {ad.brand_name}
                  </div>
                  <div className="text-[10px] text-[#5B6B63] flex items-center gap-1.5">
                    {ad.rating && (
                      <span className="inline-flex items-center gap-0.5">
                        <Star className="w-2.5 h-2.5 fill-amber-500 text-amber-500" />
                        {ad.rating}
                      </span>
                    )}
                    {ad.price_display && <span>{ad.price_display}</span>}
                  </div>
                </div>
                <button
                  onClick={() => onToggleReference(ad.id)}
                  className={`shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-1 rounded-md transition-colors cursor-pointer ${
                    isRef
                      ? "bg-[#0A5C36] text-white"
                      : "bg-[#F1F5F2] text-[#063B23] hover:bg-[#0A5C36] hover:text-white"
                  }`}
                >
                  {isRef ? (
                    <>
                      <CheckCircle2 className="w-3 h-3" /> Referenced
                    </>
                  ) : (
                    <>
                      <Plus className="w-3 h-3" /> Use Ref
                    </>
                  )}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {compact && onExpand && (
        <div className="px-4 pb-3 flex justify-center">
          <button
            onClick={onExpand}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-1.5 rounded-full bg-[#063B23] hover:bg-[#0A5C36] text-[#F8F6F0] transition-colors cursor-pointer"
          >
            View More Ads ({ads.length}) <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
    </section>
  );
}
