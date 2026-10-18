"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
import { clsx } from "clsx";
import {
  Download,
  FileText,
  LayoutGrid,
  Loader2,
  RefreshCw,
  Settings,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
export function MonitoringToolbar({
  saveWorkspaceModel,
  activeProject,
  savingWsModel,
  exportSentiment,
  setExportSentiment,
  exportLimit,
  setExportLimit,
  handleExport,
  exportingReport,
  handleBackendReport,
}: Pick<
  HubController,
  | "saveWorkspaceModel"
  | "activeProject"
  | "savingWsModel"
  | "exportSentiment"
  | "setExportSentiment"
  | "exportLimit"
  | "setExportLimit"
  | "handleExport"
  | "exportingReport"
  | "handleBackendReport"
>) {
  return (
    <div className="flex justify-between items-center print:hidden">
      <h2 className="text-4xl font-black text-slate-900 tracking-tight flex items-center gap-5">
        <div className="bg-brand p-3 rounded-2xl text-white shadow-lg shadow-brand/20">
          <LayoutGrid className="w-7 h-7" />
        </div>{" "}
        Monitoring
      </h2>
      <div className="flex items-center gap-3 bg-white p-2 rounded-2xl border border-slate-100 shadow-sm">
        {/* Per-workspace model routing: Manual (fixed tier) vs Auto (router + cascade) */}
        <div
          className="flex items-center gap-2 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-100"
          title="Model routing for this workspace"
        >
          <span className="text-[11px] font-black uppercase tracking-widest text-slate-400">
            Model
          </span>
          <button
            onClick={() =>
              saveWorkspaceModel({
                apply_mode:
                  activeProject?.apply_mode === "auto" ? "manual" : "auto",
              })
            }
            disabled={savingWsModel}
            className={clsx(
              "px-3 py-1 rounded-lg text-xs font-black uppercase tracking-widest flex items-center gap-1.5 transition-all",
              activeProject?.apply_mode === "auto"
                ? "bg-brand text-white shadow-sm"
                : "bg-white text-slate-600 border border-slate-200",
            )}
          >
            {activeProject?.apply_mode === "auto" ? (
              <>
                <Sparkles className="w-3 h-3" /> Auto
              </>
            ) : (
              <>
                <Settings className="w-3 h-3" /> Manual
              </>
            )}
          </button>
          {activeProject?.apply_mode !== "auto" && (
            <select
              value={activeProject?.model_key || "basic"}
              onChange={(e) =>
                saveWorkspaceModel({ model_key: e.target.value })
              }
              disabled={savingWsModel}
              className="bg-white text-xs font-black uppercase px-2 py-1 rounded-lg border border-slate-200 outline-none cursor-pointer"
            >
              <option value="basic">Basic</option>
              <option value="standard">Standard</option>
              <option value="pro">Pro</option>
              <option value="premium">Premium</option>
              <option value="vip">VIP</option>
            </select>
          )}
          {savingWsModel && (
            <Loader2 className="w-3 h-3 animate-spin text-brand" />
          )}
        </div>
        <Link
          href="/admin/connectors"
          className="bg-white px-6 py-2 rounded-xl border border-slate-200 font-black text-xs uppercase tracking-widest flex items-center gap-3 hover:bg-slate-50 shadow-sm text-slate-600"
        >
          <RefreshCw className="w-4 h-4 text-brand" /> Change Strategy
        </Link>
        <select
          value={exportSentiment}
          onChange={(e) => setExportSentiment(e.target.value)}
          className="bg-slate-50 text-xs font-black uppercase px-3 py-2 rounded-xl outline-none"
        >
          <option value="all">All Sentiments</option>
          <option value="positive">Teal (Positive)</option>
          <option value="negative">Coral (Negative)</option>
        </select>
        <select
          value={exportLimit}
          onChange={(e) => setExportLimit(parseInt(e.target.value))}
          className="bg-slate-50 text-xs font-black uppercase px-3 py-2 rounded-xl outline-none"
        >
          <option value={0}>Download All</option>
          <option value={100}>Last 100</option>
          <option value={500}>Last 500</option>
          <option value={1000}>Last 1000</option>
        </select>
        <button
          onClick={() => handleExport("excel")}
          className="bg-teal-50 text-teal-600 px-6 py-2 rounded-xl font-black text-xs uppercase tracking-widest hover:bg-teal-100 transition-all flex items-center gap-2"
        >
          <FileText className="w-4 h-4" /> CSV
        </button>
        <button
          onClick={handleBackendReport}
          disabled={exportingReport}
          className="bg-slate-900 text-white px-6 py-2 rounded-xl font-black text-xs uppercase tracking-widest hover:bg-slate-800 transition-all flex items-center gap-2 shadow-lg shadow-slate-200"
        >
          {exportingReport ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Download className="w-4 h-4" />
          )}
          {exportingReport ? "Building..." : "Download Report"}
        </button>
      </div>
    </div>
  );
}
