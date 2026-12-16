"use client";
import { StoreHelp } from "@/features/connectors/components/StoreHelp";


import type { HubController } from "@/features/hub/hooks/useHubController";
import { Database, Download, Loader2 } from "lucide-react";
export function HarvesterCard({
  setShowHarvestModal,
  harvestPlatform,
  setHarvestPlatform,
  harvestId,
  setHarvestId,
  harvesting,
}: Pick<
  HubController,
  | "setShowHarvestModal"
  | "harvestPlatform"
  | "setHarvestPlatform"
  | "harvestId"
  | "setHarvestId"
  | "harvesting"
>) {
  return (
    <div className="lg:col-span-1 bg-slate-900 p-5 sm:p-10 rounded-3xl shadow-2xl relative overflow-hidden group">
      <div className="relative z-10">
        <div className="flex items-center gap-3 mb-8">
          <div className="bg-emerald-500/20 p-2.5 rounded-xl text-emerald-400">
            <Database className="w-5 h-5" />
          </div>
          <h2 className="text-2xl font-black text-white tracking-tight">
            Harvester
          </h2>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setShowHarvestModal(true);
          }}
          className="space-y-4"
        >
          <select
            value={harvestPlatform}
            onChange={(e) => setHarvestPlatform(e.target.value)}
            className="w-full px-6 py-4 bg-white/5 border border-white/10 rounded-2xl text-white outline-none focus:ring-2 focus:ring-emerald-500 font-bold text-sm appearance-none"
          >
            <option className="bg-slate-900">Google Play</option>
            <option className="bg-slate-900">App Store</option>
          </select>
          <input
            type="text"
            value={harvestId}
            onChange={(e) => setHarvestId(e.target.value)}
            placeholder="Application ID or store URL"
            className="w-full px-6 py-4 bg-white/5 border border-white/10 rounded-2xl text-white outline-none"
          />
          <StoreHelp platform={harvestPlatform}/>
          <p className="text-xs text-slate-300">US · Up to 500 public reviews per download, subject to availability.</p>
          <button
            type="submit"
            disabled={harvesting || !harvestId.trim()}
            className="w-full bg-emerald-500 text-white py-5 rounded-2xl font-black uppercase text-xs tracking-widest hover:bg-emerald-600 transition-all flex items-center justify-center gap-2"
          >
            {harvesting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Download className="w-4 h-4" />
            )}{" "}
            Scrape Data
          </button>
        </form>
      </div>
    </div>
  );
}
