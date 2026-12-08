"use client";
import type { PredictionResult } from "@/types/domain";
import { clsx } from "clsx";
import { CheckCircle2, ShieldAlert, Sparkles } from "lucide-react";
export function PredictionResultPanel({
  prediction,
  selectedModelMetrics,
  selectedVersion,
}: {
  prediction: PredictionResult;
  selectedModelMetrics: { acc: string; lat: string };
  selectedVersion: string;
}) {
  const emotions = prediction.emotion_labels ?? [];
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 animate-in slide-in-from-top duration-500">
      <div className="md:col-span-2 p-6 bg-white/5 rounded-4xl border border-white/10 flex items-center gap-8">
        <div
          className={clsx(
            "p-5 rounded-2xl shadow-xl",
            prediction.sentiment === "positive"
              ? "bg-emerald-500/20 text-emerald-400"
              : prediction.sentiment === "negative"
                ? "bg-rose-500/20 text-rose-400"
                : "bg-blue-500/20 text-blue-400",
          )}
        >
          {prediction.sentiment === "positive" ? (
            <CheckCircle2 className="w-8 h-8" />
          ) : (
            <ShieldAlert className="w-8 h-8" />
          )}
        </div>
        <div>
          <p className="text-xs text-slate-500 font-black uppercase tracking-widest mb-1">
            {emotions.length ? "Predicted emotions" : "AI Classification"}
          </p>
          <p className="text-4xl font-black text-white uppercase tracking-tighter">
            {emotions.length ? emotions.join(", ").replaceAll("_", " ") : prediction.sentiment}
          </p>
          {prediction.sentiment_source === "derived_from_emotion" && (
            <p className="mt-2 text-xs text-slate-400">
              Derived sentiment: {prediction.sentiment}
              {prediction.sentiment_projection === "mixed" ? " (mixed emotions)" : ""}
            </p>
          )}
          {prediction.routing && (
            <div className="mt-3 text-xs text-slate-300">
              <p>Attempted: {prediction.routing.attempted_tiers.join(" → ")}</p>
              <p>Served by: {prediction.routing.final_tier}</p>
              {prediction.status === "degraded" && (
                <p className="text-amber-400">Used fallback result</p>
              )}
            </div>
          )}
          {prediction.auto_routing && (
            <div className="flex items-center gap-2 mt-3">
              <span className="text-[11px] font-black uppercase tracking-widest px-2.5 py-1 rounded-full bg-brand/15 text-brand flex items-center gap-1">
                <Sparkles className="w-3 h-3" />{" "}
                {prediction.auto_routing.final_tier}
              </span>
              {prediction.auto_routing.escalations > 0 && (
                <span className="text-[11px] font-bold text-slate-400">
                  escalated {prediction.auto_routing.escalations}× from{" "}
                  {prediction.auto_routing.router_start}
                </span>
              )}
            </div>
          )}
        </div>
      </div>
      <div className="p-6 bg-white/5 rounded-4xl border border-white/10 flex flex-col justify-center">
        <p className="text-xs text-slate-500 font-black uppercase mb-3">
          {emotions.length ? "Serving details" : "Real MLflow Metrics"}
        </p>
        <div className="space-y-2">
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">{emotions.length ? "Model tier:" : "Accuracy:"}</span>{" "}
            <span className="text-white font-bold">
              {emotions.length ? prediction.tier : selectedModelMetrics.acc}
            </span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">Latency:</span>{" "}
            <span className="text-white font-bold">
              {emotions.length && typeof prediction.model_info?.inference_time_ms === "number"
                ? `${prediction.model_info.inference_time_ms.toFixed(1)} ms`
                : selectedModelMetrics.lat}
            </span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-brand">v{prediction.model_version ?? selectedVersion}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
