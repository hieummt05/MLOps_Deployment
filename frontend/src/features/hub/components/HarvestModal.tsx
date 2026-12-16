"use client";
import { StoreHelp } from "@/features/connectors/components/StoreHelp";
import { clsx } from "clsx";
import { Database, Loader2, Zap } from "lucide-react";

import type { HubController } from "../hooks/useHubController";
export function HarvestModal({
  harvestId, harvestPlatform,
  setHarvestId,
  setHarvestLimit,
  harvestLimit,
  setShowHarvestModal,
  handleHarvest,
  harvesting,
}: Pick<
  HubController,
  | "harvestId" | "harvestPlatform"
  | "setHarvestId"
  | "setHarvestLimit"
  | "harvestLimit"
  | "setShowHarvestModal"
  | "handleHarvest"
  | "harvesting"
>) {
  return (
    <div className="fixed inset-0 bg-slate-900/80 backdrop-blur-sm z-[110] flex items-center justify-center p-6 animate-in fade-in duration-300">
      <div className="bg-white w-full max-w-md rounded-5xl p-5 sm:p-10 shadow-2xl relative max-h-[90vh] overflow-y-auto">
        <div className="absolute top-0 right-0 p-4 opacity-5 bg-emerald-500 rounded-bl-[3rem]">
          <Database className="w-20 h-20" />
        </div>
        <h2 className="text-2xl font-black text-slate-900 mb-2 tracking-tight">
          Harvest Options
        </h2>
        <p className="text-xs font-medium text-slate-500 mb-8 italic">
          US · Actual volume depends on available public reviews.
        </p>

        <div className="space-y-6 relative z-10">
          <div>
            <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3">
              Application ID (Target)
            </label>
            <input
              type="text"
              value={harvestId}
              onChange={(e) => setHarvestId(e.target.value)}
              placeholder={harvestPlatform==="App Store"?"324684580":"com.spotify.music"}
              className="w-full px-6 py-4 bg-slate-50 border border-slate-100 rounded-2xl outline-none font-bold text-sm mb-2"
            />
            <StoreHelp platform={harvestPlatform}/>
          </div>

          <div>
            <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3">
              Target Volume
            </label>
            <div className="grid grid-cols-2 gap-3">
              {[50, 100, 250, 500].map((val) => (
                <button
                  key={val}
                  onClick={() => setHarvestLimit(val)}
                  className={clsx(
                    "py-3 rounded-xl border-2 font-black text-xs transition-all",
                    harvestLimit === val
                      ? "border-emerald-500 bg-emerald-50 text-emerald-700"
                      : "border-slate-50 bg-slate-50 text-slate-400 hover:border-slate-100",
                  )}
                >
                  {val} Reviews
                </button>
              ))}
            </div>
          </div>

          <div className="pt-4 flex gap-3">
            <button
              onClick={() => setShowHarvestModal(false)}
              className="flex-1 py-4 rounded-2xl font-black text-xs uppercase text-slate-400 hover:bg-slate-50 transition-all"
            >
              Cancel
            </button>
            <button
              onClick={() => handleHarvest()}
              disabled={harvesting}
              className="flex-[2] bg-emerald-500 text-white py-4 rounded-2xl font-black text-xs uppercase tracking-widest hover:bg-emerald-600 transition-all shadow-lg shadow-emerald-100 flex items-center justify-center gap-2"
            >
              {harvesting ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Zap className="w-4 h-4" />
              )}{" "}
              Start Extraction
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
