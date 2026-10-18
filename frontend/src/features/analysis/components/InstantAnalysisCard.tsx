"use client";

import { PredictionResultPanel } from "@/features/analysis/components/PredictionResultPanel";
import type { HubController } from "@/features/hub/hooks/useHubController";
import { Loader2, Sparkles, Zap } from "lucide-react";
export function InstantAnalysisCard({
  selectedVersion,
  setSelectedVersion,
  modelOptions,
  handlePredict,
  review,
  setReview,
  predicting,
  prediction,
  selectedModelMetrics,
}: Pick<
  HubController,
  | "selectedVersion"
  | "setSelectedVersion"
  | "modelOptions"
  | "handlePredict"
  | "review"
  | "setReview"
  | "predicting"
  | "prediction"
  | "selectedModelMetrics"
>) {
  return (
    <div className="lg:col-span-2 bg-slate-900 p-10 rounded-3xl shadow-2xl relative overflow-hidden group border border-white/5 flex flex-col justify-center">
      <div className="absolute top-0 right-0 -mt-20 -mr-20 w-80 h-80 bg-brand opacity-20 blur-[120px]"></div>
      <div className="relative z-10">
        <div className="flex justify-between items-start mb-8">
          <div className="flex items-center gap-3">
            <div className="bg-brand/20 p-2.5 rounded-xl text-brand">
              <Sparkles className="w-5 h-5 fill-brand" />
            </div>
            <h2 className="text-2xl font-black text-white tracking-tight">
              Instant Analysis
            </h2>
          </div>
          <select
            value={selectedVersion}
            onChange={(e) => setSelectedVersion(e.target.value)}
            className="bg-white/10 border border-white/10 rounded-xl px-4 py-2 text-xs font-black uppercase text-slate-300 outline-none focus:ring-1 focus:ring-brand cursor-pointer"
          >
            <option value="Production" className="bg-slate-900">
              Current Production
            </option>
            {modelOptions.map((m) => (
              <option
                key={m.version}
                value={m.version}
                className="bg-slate-900"
              >
                Version {m.version} ({m.current_stage})
              </option>
            ))}
          </select>
        </div>

        <form onSubmit={handlePredict} className="relative mb-10">
          <input
            type="text"
            value={review}
            onChange={(e) => setReview(e.target.value)}
            placeholder="Enter feedback for deep sentiment extraction..."
            className="w-full pl-8 pr-44 py-6 bg-white/5 border border-white/10 rounded-4xl outline-none focus:ring-2 focus:ring-brand text-white transition-all font-medium"
          />
          <button
            type="submit"
            disabled={predicting || !review.trim()}
            className="absolute right-3 top-3 bottom-3 bg-brand text-white px-8 rounded-2xl font-black text-xs uppercase tracking-widest hover:opacity-90 disabled:opacity-50 transition-all flex items-center gap-2"
          >
            {predicting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Zap className="w-4 h-4 fill-white" />
            )}{" "}
            Extract
          </button>
        </form>

        {prediction ? (
          <PredictionResultPanel
            prediction={prediction}
            selectedModelMetrics={selectedModelMetrics}
            selectedVersion={selectedVersion}
          />
        ) : (
          <p className="text-slate-400 text-xs font-medium italic pl-4 border-l-2 border-brand/50">
            Results here are platform-wide.
          </p>
        )}
      </div>
    </div>
  );
}
