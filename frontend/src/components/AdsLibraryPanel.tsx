"use client";

import React, { useMemo, useState } from "react";
import {
  ArrowRight,
  BarChart2,
  BookOpen,
  Building2,
  CheckCircle2,
  Film,
  Filter,
  Loader2,
  Play,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Star,
  Tag,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { ScrapedAd } from "@/lib/types";

interface AdsLibraryPanelProps {
  ads: ScrapedAd[];
  selectedReferenceIds: string[];
  onToggleReference: (id: string) => void;
  onInspectAd: (ad: ScrapedAd) => void;
  onRefresh: () => Promise<void>;
  compact?: boolean;
  onExpand?: () => void;
}

const AD_TYPES = [
  "All",
  "Running Videos",
  "Sponsored Brand",
  "Sponsored Brands Video",
  "Sponsored Products Video",
  "Sponsored Display",
  "Sponsored Products",
];

export function AdsLibraryPanel({
  ads,
  selectedReferenceIds,
  onToggleReference,
  onInspectAd,
  onRefresh,
  compact = false,
  onExpand,
}: AdsLibraryPanelProps) {
  const [activeType, setActiveType] = useState<string>("All");
  const [selectedBrands, setSelectedBrands] = useState<string[]>([]);
  const [activeKeyword, setActiveKeyword] = useState<string>("All");
  const [searchText, setSearchText] = useState("");
  const [scrapeKeyword, setScrapeKeyword] = useState("insulated water bottle");
  const [videoAsins, setVideoAsins] = useState("B0D8J2ZB8P, B0BZYCJK89");
  const [marketplace, setMarketplace] = useState("US");
  const [scraping, setScraping] = useState(false);
  const [pullingVideos, setPullingVideos] = useState(false);
  const [scrapeMessage, setScrapeMessage] = useState<string | null>(null);
  const [showScrapeForm, setShowScrapeForm] = useState(false);

  const videoCount = useMemo(
    () => ads.filter((a) => a.ad_type.toLowerCase().includes("video")).length,
    [ads]
  );

  const uniqueBrands = useMemo(() => {
    const counts = new Map<string, number>();
    ads.forEach((a) => counts.set(a.brand_name, (counts.get(a.brand_name) || 0) + 1));
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .map(([name, count]) => ({ name, count }));
  }, [ads]);

  const uniqueKeywords = useMemo(() => {
    const set = new Set<string>();
    ads.forEach((a) => {
      if (a.search_keyword) set.add(a.search_keyword);
    });
    return Array.from(set);
  }, [ads]);

  function toggleBrand(brand: string) {
    setSelectedBrands((prev) =>
      prev.includes(brand) ? prev.filter((b) => b !== brand) : [...prev, brand]
    );
  }

  const filteredAds = ads.filter((ad) => {
    const isVideo = ad.ad_type.toLowerCase().includes("video");
    const matchesType =
      activeType === "All" ||
      (activeType === "Running Videos" ? isVideo : ad.ad_type === activeType);
    const matchesBrand =
      selectedBrands.length === 0 || selectedBrands.includes(ad.brand_name);
    const matchesKeyword =
      activeKeyword === "All" || ad.search_keyword === activeKeyword;
    const matchesSearch =
      !searchText.trim() ||
      ad.headline.toLowerCase().includes(searchText.toLowerCase()) ||
      ad.brand_name.toLowerCase().includes(searchText.toLowerCase()) ||
      ad.search_keyword.toLowerCase().includes(searchText.toLowerCase());
    return matchesType && matchesBrand && matchesKeyword && matchesSearch;
  });

  // In compact Command Center mode on "All", showcase playable MP4 videos first + a Sponsored Brand
  const visibleAds = useMemo(() => {
    if (!compact) return filteredAds;
    if (activeType !== "All" || selectedBrands.length > 0 || activeKeyword !== "All") {
      return filteredAds.slice(0, 3);
    }
    const playable = filteredAds.filter((a) => Boolean(a.video_url));
    const otherVideos = filteredAds.filter(
      (a) => !a.video_url && a.ad_type.toLowerCase().includes("video")
    );
    const nonVideos = filteredAds.filter((a) => !a.ad_type.toLowerCase().includes("video"));
    const mixed: ScrapedAd[] = [];
    for (const v of [...playable, ...otherVideos]) {
      if (mixed.length >= 2) break;
      mixed.push(v);
    }
    for (const ad of nonVideos) {
      if (mixed.length >= 3) break;
      mixed.push(ad);
    }
    return mixed.length > 0 ? mixed : filteredAds.slice(0, 3);
  }, [compact, filteredAds, activeType, selectedBrands, activeKeyword]);

  async function handlePullLiveVideos() {
    const parsedAsins = videoAsins
      .split(/[,\s]+/)
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
    setPullingVideos(true);
    setScrapeMessage(null);
    try {
      const res = await api.pullLiveVideos({
        asins: parsedAsins.length ? parsedAsins : ["B0D8J2ZB8P"],
        search_keyword: scrapeKeyword.trim() || "insulated water bottle",
        marketplace,
        max_reviews_scan: 35,
      });
      setScrapeMessage(
        `Live MP4 pull complete: found ${res.received_count} Amazon MP4 video(s) (${res.cleaned_inserted_count} newly added, ${res.duplicates_skipped} already in library).`
      );
      setActiveType("Running Videos");
      await onRefresh();
    } catch (err) {
      setScrapeMessage(err instanceof Error ? err.message : "Live video pull failed");
    } finally {
      setPullingVideos(false);
    }
  }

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
            1) Ads &amp; Video Library
          </h2>
          <span className="inline-flex items-center gap-1 text-[11px] bg-[#137A4B] text-white px-2 py-0.5 rounded-full font-semibold">
            <Film className="w-3 h-3" /> {videoCount} Running Videos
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

      {/* Expandable Search & Live Video Discovery Drawer */}
      {showScrapeForm && (
        <div className="bg-[#F2EFE7] border-b border-[#D9DFD7] px-4 py-3 space-y-2.5">
          <form onSubmit={handlePullAds} className="flex flex-wrap items-center gap-2.5">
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
              {scraping ? "Pulling Live Amazon..." : "Pull Search Ads"}
            </button>
          </form>

          <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-[#DFDFD6]">
            <div className="flex-1 min-w-[200px]">
              <input
                type="text"
                value={videoAsins}
                onChange={(e) => setVideoAsins(e.target.value)}
                placeholder="Amazon ASINs for live MP4 video pull (e.g. B0D8J2ZB8P, B0BZYCJK89)"
                className="w-full px-3 py-1.5 text-xs font-mono rounded-lg border border-[#C6D1C8] bg-white focus:outline-none focus:ring-2 focus:ring-[#0A5C36]"
              />
            </div>
            <button
              type="button"
              onClick={handlePullLiveVideos}
              disabled={pullingVideos}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#1C2421] hover:bg-[#063B23] text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
            >
              {pullingVideos ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Film className="w-3.5 h-3.5" />}
              {pullingVideos ? "Pulling Live MP4 Videos (~30s)..." : "Pull Live MP4 Videos"}
            </button>
          </div>

          {scrapeMessage && (
            <div className="w-full text-xs text-[#0A5C36] font-medium flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
              {scrapeMessage}
            </div>
          )}
        </div>
      )}

      {/* Filter Row 1: Ad Types (including Running Videos, SBV, SP Video) + Search */}
      <div className="px-4 pt-3 pb-1.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {AD_TYPES.map((type) => {
            const active = activeType === type;
            const isVideoPill = type.toLowerCase().includes("video");
            return (
              <button
                key={type}
                onClick={() => setActiveType(type)}
                className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold transition-all cursor-pointer border ${
                  active
                    ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                    : isVideoPill
                    ? "bg-[#EDF5F0] text-[#063B23] border-[#B8D4C2] hover:border-[#0A5C36]"
                    : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                }`}
              >
                {isVideoPill && <Play className="w-2.5 h-2.5 fill-current" />}
                {type}
                {type === "Running Videos" ? ` (${videoCount})` : ""}
              </button>
            );
          })}
        </div>
        {!compact && (
          <div className="relative min-w-[210px]">
            <Search className="w-3.5 h-3.5 text-[#5D6D65] absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Filter brand, ASIN, or keyword..."
              className="w-full pl-8 pr-3 py-1 text-xs rounded-full border border-[#D3DBD4] bg-white focus:outline-none focus:ring-1 focus:ring-[#0A5C36]"
            />
          </div>
        )}
      </div>

      {/* Filter Row 2: Multi-Brand Selector + Keyword Selector */}
      <div className="px-4 py-2 space-y-2 border-b border-[#EAEEE9] bg-[#F8F6F0]/60">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wide text-[#4D5F56] mr-1">
            <Building2 className="w-3 h-3 text-[#0A5C36]" /> Brands:
          </span>
          <button
            onClick={() => setSelectedBrands([])}
            className={`px-2.5 py-0.5 rounded-md text-[11px] font-semibold border cursor-pointer transition-colors ${
              selectedBrands.length === 0
                ? "bg-[#063B23] text-white border-[#063B23]"
                : "bg-white text-[#3B4C43] border-[#D3DBD4] hover:border-[#0A5C36]"
            }`}
          >
            All ({ads.length})
          </button>
          {uniqueBrands.map((b) => {
            const selected = selectedBrands.includes(b.name);
            return (
              <button
                key={b.name}
                onClick={() => toggleBrand(b.name)}
                className={`px-2.5 py-0.5 rounded-md text-[11px] font-semibold border cursor-pointer transition-colors ${
                  selected
                    ? "bg-[#137A4B] text-white border-[#137A4B]"
                    : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                }`}
              >
                {b.name} ({b.count})
              </button>
            );
          })}
        </div>

        {uniqueKeywords.length > 1 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wide text-[#4D5F56] mr-1">
              <Tag className="w-3 h-3 text-[#0A5C36]" /> Keywords:
            </span>
            <button
              onClick={() => setActiveKeyword("All")}
              className={`px-2.5 py-0.5 rounded-md text-[11px] font-semibold border cursor-pointer transition-colors ${
                activeKeyword === "All"
                  ? "bg-[#063B23] text-white border-[#063B23]"
                  : "bg-white text-[#3B4C43] border-[#D3DBD4] hover:border-[#0A5C36]"
              }`}
            >
              All Keywords
            </button>
            {uniqueKeywords.map((kw) => {
              const active = activeKeyword === kw;
              return (
                <button
                  key={kw}
                  onClick={() => setActiveKeyword(kw)}
                  className={`px-2.5 py-0.5 rounded-md text-[11px] font-semibold border cursor-pointer transition-colors ${
                    active
                      ? "bg-[#0A5C36] text-white border-[#0A5C36]"
                      : "bg-white text-[#1C2421] border-[#D3DBD4] hover:border-[#0A5C36]"
                  }`}
                >
                  &quot;{kw}&quot;
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Ad & Video Cards Grid */}
      <div
        className={`p-4 pt-3 grid gap-3 ${
          compact ? "grid-cols-1 md:grid-cols-3" : "grid-cols-1 sm:grid-cols-2 xl:grid-cols-3"
        }`}
      >
        {visibleAds.map((ad) => {
          const isRef = selectedReferenceIds.includes(ad.id);
          const isVideo = ad.ad_type.toLowerCase().includes("video");
          const isSpVideo = ad.ad_type === "Sponsored Products Video";
          return (
            <div
              key={ad.id}
              onClick={() => onInspectAd(ad)}
              className={`group rounded-xl border bg-white p-3 flex flex-col justify-between transition-all cursor-pointer ${
                isRef
                  ? "border-[#0A5C36] ring-2 ring-[#0A5C36]/20"
                  : isVideo
                  ? "border-[#0A5C36]/50 hover:border-[#0A5C36] hover:shadow-md"
                  : "border-[#DCE3DC] hover:border-[#0A5C36] hover:shadow-md"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span
                    className={`inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full ${
                      isVideo ? "bg-[#1C2421] text-[#A8D5BA]" : "bg-[#0A5C36] text-white"
                    }`}
                  >
                    {isVideo && <Play className="w-2.5 h-2.5 fill-current" />}
                    {ad.ad_type}
                  </span>
                  <span className="text-[10px] font-semibold text-[#4E6157] flex items-center gap-0.5">
                    <Filter className="w-3 h-3" /> Q:{ad.quality_score}
                  </span>
                </div>

                <div className="grid grid-cols-12 gap-2.5 items-center">
                  <div className="col-span-7">
                    <h3 className="text-sm font-bold leading-snug text-[#1C2421] line-clamp-2 group-hover:text-[#0A5C36] transition-colors">
                      {ad.headline}
                    </h3>
                    <p className="text-[11px] text-[#516058] mt-1 line-clamp-2">
                      {ad.subheadline}
                    </p>
                  </div>
                  <div className="col-span-5 relative">
                    {ad.video_url ? (
                      <video
                        src={ad.video_url}
                        poster={resolveMediaUrl(ad.image_url)}
                        muted
                        playsInline
                        preload="metadata"
                        className="w-full aspect-square object-cover rounded-lg border border-[#0A5C36]/40 bg-black"
                      />
                    ) : (
                      <img
                        src={resolveMediaUrl(ad.image_url)}
                        alt={ad.headline}
                        className="w-full aspect-square object-cover rounded-lg border border-[#E5EAE5]"
                      />
                    )}
                    {isVideo && (
                      <>
                        <div className="absolute inset-0 rounded-lg bg-black/20 flex items-center justify-center pointer-events-none">
                          <div className="w-9 h-9 rounded-full bg-[#063B23]/90 border-2 border-white text-white flex items-center justify-center shadow-md group-hover:scale-110 transition-transform">
                            <Play className="w-4 h-4 fill-white ml-0.5" />
                          </div>
                        </div>
                        <span className="absolute bottom-1 left-1 text-[9px] font-bold px-1.5 py-0.5 rounded bg-black/85 text-[#A8D5BA]">
                          {ad.video_url ? "▶ PLAYABLE MP4" : isSpVideo ? "00:10 SILENT" : "00:15 SBV"}
                        </span>
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div className="mt-3 pt-2.5 border-t border-[#ECEFE9] space-y-2">
                <div className="flex items-center justify-between gap-2">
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
                  <span className="text-[10px] font-mono text-[#5B6B63] bg-[#F4F6F3] px-1.5 py-0.5 rounded truncate max-w-[115px]">
                    {ad.search_keyword}
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onInspectAd(ad);
                    }}
                    className={`flex-1 inline-flex items-center justify-center gap-1 text-[11px] font-bold px-2 py-1.5 rounded-lg transition-colors cursor-pointer ${
                      isVideo
                        ? "bg-[#137A4B] hover:bg-[#063B23] text-white"
                        : "bg-[#063B23] hover:bg-[#0A5C36] text-white"
                    }`}
                  >
                    {isVideo ? (
                      <>
                        <Film className="w-3 h-3" /> Breakdown &amp; Reverse-Engineer
                      </>
                    ) : (
                      <>
                        <BarChart2 className="w-3 h-3" /> Analyze Ad &amp; Video Plan
                      </>
                    )}
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleReference(ad.id);
                    }}
                    className={`shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1.5 rounded-lg transition-colors cursor-pointer ${
                      isRef
                        ? "bg-[#0A5C36] text-white"
                        : "bg-[#F1F5F2] text-[#063B23] hover:bg-[#0A5C36] hover:text-white"
                    }`}
                  >
                    {isRef ? (
                      <>
                        <CheckCircle2 className="w-3 h-3" /> Ref
                      </>
                    ) : (
                      <>
                        <Plus className="w-3 h-3" /> Ref
                      </>
                    )}
                  </button>
                </div>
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
            Explore All Brands, Ads &amp; Running Videos ({ads.length}) <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
    </section>
  );
}
