"use client";
import type { PredictionResult } from "@/types/domain";
import { emotionName } from "@/types/domain";
import { Sparkles } from "lucide-react";
export function PredictionResultPanel({
  prediction,
}: {
  prediction: PredictionResult;
}) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 animate-in slide-in-from-top duration-500">
      <div className="md:col-span-2 p-6 bg-white/5 rounded-4xl border border-white/10 flex flex-wrap items-center gap-4 break-words">
        <div className="p-4 rounded-2xl bg-emerald-500/15 text-emerald-400">
          <Sparkles className="w-7 h-7" />
        </div>
        <div>
          <p className="text-xs text-slate-400 font-black uppercase tracking-widest mb-1">
            Predicted emotion
          </p>
          <p className="text-3xl font-black text-white uppercase tracking-tight">
            {emotionName(prediction.emotion)}
          </p>
          {prediction.routing && (
            <div className="mt-3 text-xs text-slate-300">
              <p>Attempted: {prediction.routing.attempted_tiers.join(" → ")}</p>
              {prediction.routing.reason && <p>Decision: {prediction.routing.reason.replaceAll("_"," ")}</p>}
              {prediction.routing.total_ms != null && <p>Serving total: {prediction.routing.total_ms.toFixed(1)} ms</p>}
              <p>Served by: {prediction.routing.final_tier}</p>
              {prediction.routing.basic_score != null && prediction.routing.threshold != null && (
                <p>Basic score: {prediction.routing.basic_score.toFixed(4)} · Threshold: {prediction.routing.threshold.toFixed(2)}</p>
              )}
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
          Serving details
        </p>
        <div className="space-y-2">
          <div className="flex flex-wrap gap-1 justify-between text-xs">
            <span className="text-slate-400">Model tier:</span>{" "}
            <span className="text-white font-bold">
              {prediction.routing?.final_tier ?? prediction.tier ?? "—"}
            </span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">Latency:</span>{" "}
            <span className="text-white font-bold">
              {typeof prediction.model_info?.inference_time_ms === "number"
                ? `${prediction.model_info.inference_time_ms.toFixed(1)} ms`
                : "Chưa có dữ liệu"}
            </span>
          </div>
          <p className="text-xs text-slate-300">Model score: {Number.isFinite(prediction.confidence) ? (prediction.confidence*100).toFixed(2)+"%" : "—"}</p>
          <p className="text-xs text-slate-300">Status: {prediction.status ?? "—"}</p>
          <div className="flex justify-between text-xs">
            <span className="text-brand break-all">Version: </span><span className="text-brand break-all">{prediction.model_version ?? prediction.model_info?.version ?? "—"}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
