"use client";

import React, { useRef, useState } from "react";
import {
  CheckCircle2,
  Film,
  FolderKanban,
  Loader2,
  Trash2,
  Upload,
} from "lucide-react";
import { api, resolveMediaUrl } from "@/lib/api";
import type { BrandAsset } from "@/lib/types";

interface AssetLibraryPanelProps {
  assets: BrandAsset[];
  selectedAssetIds: string[];
  onToggleAsset: (id: string) => void;
  onRefresh: () => Promise<void>;
  compact?: boolean;
}

export function AssetLibraryPanel({
  assets,
  selectedAssetIds,
  onToggleAsset,
  onRefresh,
  compact = false,
}: AssetLibraryPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [assetType, setAssetType] = useState("Product Photo");
  const [uploadNotice, setUploadNotice] = useState<string | null>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setUploading(true);
    setUploadNotice(null);
    try {
      for (const file of Array.from(files)) {
        const form = new FormData();
        form.append("file", file);
        form.append("title", file.name.replace(/\.[^.]+$/, ""));
        form.append("brand_name", "Everleaf Outdoor Gear");
        form.append("asset_type", file.type.startsWith("video/") ? "Video" : assetType);
        form.append("uploaded_by", "Brand / Agency Upload");
        form.append("tags", "uploaded,campaign");
        await api.uploadAsset(form);
      }
      setUploadNotice(`Uploaded ${files.length} creative asset(s) ready for AI Studio.`);
      await onRefresh();
    } catch (err) {
      setUploadNotice(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  async function handleDelete(id: string, e: React.MouseEvent) {
    e.stopPropagation();
    await api.deleteAsset(id);
    await onRefresh();
  }

  const displayed = compact ? assets.slice(0, 3) : assets;

  return (
    <section className="bg-[#FDFBF7] rounded-2xl border border-[#D9DFD7] shadow-sm overflow-hidden flex flex-col">
      {/* Header matching mockup */}
      <div className="bg-[#063B23] text-[#F8F6F0] px-4 py-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <FolderKanban className="w-4 h-4 text-[#A8D5BA]" />
          <h2 className="font-[family-name:var(--font-barlow-condensed)] text-lg tracking-wide font-bold uppercase">
            2) Asset Library
          </h2>
        </div>
        <div className="flex items-center gap-2">
          {!compact && (
            <select
              value={assetType}
              onChange={(e) => setAssetType(e.target.value)}
              className="text-xs bg-[#0A5C36] text-white border border-white/20 rounded-lg px-2.5 py-1.5"
            >
              <option>Product Photo</option>
              <option>Lifestyle</option>
              <option>Video</option>
              <option>Brand Logo</option>
            </select>
          )}
          <button
            onClick={() => inputRef.current?.click()}
            disabled={uploading}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#137A4B] hover:bg-[#0A5C36] text-white transition-colors cursor-pointer"
          >
            {uploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
            Upload Assets
          </button>
        </div>
      </div>

      <input
        ref={inputRef}
        type="file"
        multiple
        accept="image/*,video/*"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files)}
      />

      {uploadNotice && (
        <div className="px-4 py-2 bg-[#E9F3EC] border-b border-[#CBE0D2] text-xs text-[#063B23] font-medium">
          {uploadNotice}
        </div>
      )}

      {/* Gallery + Drag & Drop tile */}
      <div
        className={`p-4 grid gap-3 ${
          compact ? "grid-cols-2 sm:grid-cols-4" : "grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5"
        }`}
      >
        {displayed.map((asset) => {
          const selected = selectedAssetIds.includes(asset.id);
          const isVideo = asset.asset_type === "Video" || asset.mime_type.startsWith("video/");
          return (
            <div
              key={asset.id}
              onClick={() => onToggleAsset(asset.id)}
              className={`group relative rounded-xl overflow-hidden border cursor-pointer transition-all aspect-[4/4.3] bg-[#1C2421] ${
                selected
                  ? "border-[#0A5C36] ring-2 ring-[#0A5C36]"
                  : "border-[#D6DED7] hover:border-[#137A4B]"
              }`}
            >
              <img
                src={resolveMediaUrl(asset.file_url)}
                alt={asset.title}
                className="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-300"
              />
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 via-black/35 to-transparent p-2.5 pt-8">
                <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#063B23]/90 text-[#F8F6F0] text-[10px] font-semibold">
                  {isVideo && <Film className="w-3 h-3" />}
                  {isVideo && asset.duration_seconds
                    ? `Video 00:${String(asset.duration_seconds).padStart(2, "0")}`
                    : asset.asset_type}
                </div>
                {!compact && (
                  <div className="text-[11px] font-semibold text-white truncate mt-1">
                    {asset.title}
                  </div>
                )}
              </div>

              {selected && (
                <div className="absolute top-2 left-2 bg-[#0A5C36] text-white rounded-full p-0.5 shadow">
                  <CheckCircle2 className="w-4 h-4" />
                </div>
              )}

              {!compact && (
                <button
                  onClick={(e) => handleDelete(asset.id, e)}
                  title="Remove asset"
                  className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 bg-black/65 hover:bg-red-600 text-white p-1.5 rounded-full transition-all cursor-pointer"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          );
        })}

        {/* Drag & Drop Upload Box matching mockup */}
        <div
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          className={`rounded-xl border-2 border-dashed flex flex-col items-center justify-center text-center p-3 cursor-pointer transition-colors aspect-[4/4.3] ${
            dragging
              ? "border-[#0A5C36] bg-[#E6F2EA]"
              : "border-[#B8C6BC] bg-[#F4F2EB] hover:border-[#0A5C36] hover:bg-[#EDF4EF]"
          }`}
        >
          <div className="w-10 h-10 rounded-full bg-white border border-[#D4DDD6] flex items-center justify-center mb-2 shadow-xs">
            <Upload className="w-5 h-5 text-[#063B23]" />
          </div>
          <div className="text-xs font-bold text-[#1C2421] leading-snug">
            Drag &amp; Drop Photos or Videos
          </div>
          <div className="text-[11px] text-[#5D6D65] mt-1">or click to browse</div>
        </div>
      </div>
    </section>
  );
}
