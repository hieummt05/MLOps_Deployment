"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
import { clsx } from "clsx";
import { CheckCircle2, Loader2, Settings, Sparkles, Zap } from "lucide-react";
export function GlobalRoutingPanel({
  applyMode,
  handleSaveGlobalModel,
  savingGlobalModel,
  setApplyMode,
  name,
  desc,
  setGlobalModel,
  globalModel,
}: Pick<
  HubController,
  | "applyMode"
  | "handleSaveGlobalModel"
  | "savingGlobalModel"
  | "setApplyMode"
  | "name"
  | "desc"
  | "setGlobalModel"
  | "globalModel"
>) {
  return (
    <div className="bg-white p-5 sm:p-10 rounded-3xl shadow-xl shadow-slate-100/50 border border-slate-50 mb-10">
      <div className="flex flex-wrap gap-3 justify-between items-center mb-8">
        <div className="flex flex-wrap items-center gap-4">
          <div className="bg-slate-900 p-3 rounded-2xl text-brand shadow-lg shadow-brand/10">
            <Settings className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-2xl font-black text-slate-900 tracking-tight uppercase">
              Global AI Gateway
            </h2>
            <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mt-1">
              {applyMode === "auto"
                ? "Auto Apply: Basic → VIP"
                : "Choose one default emotion model"}
            </p>
          </div>
        </div>
        <button
          onClick={handleSaveGlobalModel}
          disabled={savingGlobalModel}
          className="bg-brand text-slate-900 px-8 py-3 rounded-2xl font-black text-xs uppercase tracking-widest shadow-lg shadow-brand/20 hover:scale-105 transition-all flex items-center gap-2"
        >
          {savingGlobalModel ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Zap className="w-4 h-4 fill-slate-900" />
          )}
          Apply Globally
        </button>
      </div>

      {/* Mode toggle: Manual (pin one tier) vs Auto (Basic → VIP) */}
      <div className="flex flex-wrap items-center gap-3 mb-6">
        <button
          onClick={() => setApplyMode("manual")}
          className={clsx(
            "flex items-center gap-2 px-5 py-2.5 rounded-2xl font-black text-[11px] uppercase tracking-widest border-2 transition-all",
            applyMode === "manual"
              ? "border-brand bg-brand/5 text-slate-900"
              : "border-slate-200 text-slate-400 hover:border-slate-300",
          )}
        >
          <Settings className="w-3.5 h-3.5" /> Manual
        </button>
        <button
          onClick={() => setApplyMode("auto")}
          className={clsx(
            "flex items-center gap-2 px-5 py-2.5 rounded-2xl font-black text-[11px] uppercase tracking-widest border-2 transition-all",
            applyMode === "auto"
              ? "border-brand bg-brand/5 text-slate-900"
              : "border-slate-200 text-slate-400 hover:border-slate-300",
          )}
        >
          <Sparkles className="w-3.5 h-3.5" /> Auto Apply
        </button>
        {applyMode === "auto" && (
          <span className="text-xs font-bold text-slate-400 italic ml-1">
            Basic is retained if VIP is unavailable. Auto Routing is only available in Bulk Analysis.
          </span>
        )}
      </div>

      <div
        className={clsx(
          "grid grid-cols-1 md:grid-cols-3 gap-4 transition-opacity",
          applyMode === "auto" && "opacity-40 pointer-events-none",
        )}
      >
        {[
          {
            id: "basic",
            name: "Basic",
            desc: "Logistic Regression. Extremely fast, low RAM.",
            color: "border-slate-200 hover:border-slate-400",
          },
          {
            id: "pro",
            name: "Pro",
            desc: "FastText-style subword classifier.",
            color: "border-indigo-200 hover:border-indigo-400",
          },
          {
            id: "vip",
            name: "VIP",
            desc: "DistilBERT Transformer.",
            color:
              "border-amber-200 hover:border-amber-400 bg-gradient-to-br from-amber-50 to-transparent",
          },
        ].map((tier) => (
          <div
            key={tier.id}
            onClick={() => setGlobalModel(tier.id)}
            className={clsx(
              "p-6 rounded-4xl border-2 cursor-pointer transition-all relative overflow-hidden",
              globalModel === tier.id
                ? "border-brand bg-brand/5 shadow-lg shadow-brand/10 scale-105 z-10"
                : tier.color,
            )}
          >
            {globalModel === tier.id && (
              <div className="absolute top-4 right-4 text-brand">
                <CheckCircle2 className="w-4 h-4" />
              </div>
            )}
            <p className="font-black text-sm text-slate-900 mb-2 uppercase">
              {tier.name}
            </p>
            <p className="text-[11px] font-bold text-slate-500 leading-relaxed">
              {tier.desc}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
