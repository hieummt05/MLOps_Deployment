"use client";
import { clsx } from "clsx";
import { Info, ShieldAlert } from "lucide-react";
import type { TierPrediction } from "@/types/domain";
export const TierResultCard = ({
  tier,
  data,
}: {
  tier: string;
  data: TierPrediction;
}) => {
  const isError = data.sentiment === "error";
  return (
    <div
      className={clsx(
        "bg-white p-6 rounded-[2.5rem] border shadow-sm transition-all hover:shadow-xl group relative overflow-hidden flex flex-col items-center text-center",
        isError ? "border-slate-100 opacity-50" : "border-slate-50",
      )}
    >
      <div className="absolute top-0 left-0 w-full h-1 bg-brand opacity-0 group-hover:opacity-100 transition-opacity"></div>
      <span className="text-[11px] font-bold text-slate-400 uppercase tracking-[0.2em] mb-4">
        {tier}
      </span>

      <div
        className={clsx(
          "w-14 h-14 rounded-2xl flex items-center justify-center mb-4 shadow-xl transition-transform group-hover:scale-110",
          data.sentiment === "positive"
            ? "bg-emerald-500 text-white shadow-emerald-200"
            : data.sentiment === "negative"
              ? "bg-rose-500 text-white shadow-rose-200"
              : data.sentiment === "neutral"
                ? "bg-indigo-500 text-white shadow-indigo-200"
                : "bg-slate-100 text-slate-400 shadow-none",
        )}
      >
        {data.sentiment === "positive" ? (
          <CheckCircle2 className="w-6 h-6" />
        ) : data.sentiment === "negative" ? (
          <ShieldAlert className="w-6 h-6" />
        ) : (
          <Info className="w-6 h-6" />
        )}
      </div>

      <h3 className="text-lg font-semibold text-slate-900 uppercase tracking-tighter mb-1">
        {isError ? "OFFLINE" : data.sentiment}
      </h3>
      <p className="text-xs font-bold text-slate-400 mb-4 uppercase tracking-widest">
        {isError
          ? "Service Unavailable"
          : `${(data.confidence * 100).toFixed(1)}% Confidence`}
      </p>

      <div className="mt-auto w-full pt-4 border-t border-slate-50 space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-[11px] font-bold text-slate-300 uppercase">
            Version
          </span>
          <span className="text-[11px] font-bold text-slate-500">
            {data.version}
          </span>
        </div>
      </div>
    </div>
  );
};
export const CheckCircle2 = ({ className }: { className?: string }) => (
  <svg
    className={className}
    fill="none"
    viewBox="0 0 24 24"
    stroke="currentColor"
    strokeWidth="3"
  >
    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
  </svg>
);
