"use client";
import { clsx } from "clsx";
import { Sparkles } from "lucide-react";
import { emotionName, emotionStyle } from "@/types/domain";
import type { TierPrediction } from "@/types/domain";
export const TierResultCard = ({
  tier,
  data,
}: {
  tier: string;
  data: TierPrediction;
}) => {
  const isError = !data.emotion;
  const ms = (n?:number) => n == null ? "—" : n.toFixed(1)+" ms";
  return (
    <article className="bg-white p-6 rounded-3xl border border-slate-100 shadow-sm">
      <div className="flex items-center justify-between gap-2 mb-4">
        <h3 className="font-black uppercase">{tier} <span className="text-xs text-slate-500 normal-case">{data.version}</span></h3>
        <span className={clsx("rounded-xl px-3 py-1 font-bold uppercase",data.emotion && emotionStyle[data.emotion])}>
          {isError ? "Offline" : emotionName(data.emotion)}
        </span>
      </div>
      <div className="grid grid-cols-3 text-xs gap-2 text-slate-500">
        <p>Model score<b className="block text-slate-900 mt-1">{data.confidence == null ? "—" : (data.confidence*100).toFixed(1)+"%"}</b></p>
        <p>Inference<b className="block text-slate-900 mt-1">{ms(data.inference_time_ms)}</b></p>
        <p>HTTP total<b className="block text-slate-900 mt-1">{ms(data.http_ms)}</b></p>
      </div>
    </article>
  );
};
