"use client";

import { formatLatency, formatPercent } from "@/lib/formatters/metrics";
import { BarChart3, Loader2, MessageSquare, Sparkles, Zap } from "lucide-react";
import { TierResultCard } from "./components/TierResultCard";

import { useComparison } from "./hooks/useComparison";

export default function CompareScreen() {
  const {compareText,setCompareText,results,comparing,handleCompare} = useComparison();

  return (
    <div className="max-w-[1600px] mx-auto py-10 px-8 animate-in fade-in duration-700 pb-20">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 mb-16 items-stretch">
        {/* LEFT COLUMN: Header & Input */}
        <div className="flex flex-col h-full">
          <div className="mb-10">
            <div className="inline-flex items-center gap-3 bg-brand/10 text-brand px-5 py-1.5 rounded-full font-bold text-[11px] uppercase tracking-widest mb-6">
              <Sparkles className="w-3.5 h-4 fill-brand" /> AI Neural Comparison
            </div>
            <h1 className="text-5xl font-black text-slate-900 mb-4 tracking-tight">
              Cross-Tier <span className="text-brand">Benchmarking</span>
            </h1>
            <p className="text-slate-500 text-base font-medium italic">
              Enter feedback to see how all 3 model tiers interpret sentiment
              side-by-side.
            </p>
          </div>

          <div className="bg-slate-900 p-10 rounded-[3.5rem] shadow-2xl shadow-slate-200 border border-white/5 relative overflow-hidden group flex-1 flex flex-col">
            <div className="absolute top-0 right-0 -mt-20 -mr-20 w-64 h-64 bg-brand opacity-10 blur-[100px] transition-all group-hover:opacity-20"></div>
            <form
              onSubmit={handleCompare}
              className="relative z-10 flex flex-col h-full"
            >
              <div className="flex items-center gap-4 text-white mb-6">
                <MessageSquare className="w-5 h-5 text-brand" />
                <label className="text-lg font-bold uppercase tracking-tight">
                  Input Live Feedback
                </label>
              </div>

              <textarea
                value={compareText}
                onChange={(e) => setCompareText(e.target.value)}
                placeholder="Example: 'The Spotify update is amazing...'"
                className="w-full flex-1 min-h-[150px] p-8 bg-white/5 border border-white/10 rounded-[2.5rem] outline-none focus:ring-4 focus:ring-brand/30 text-white text-lg font-medium transition-all placeholder:text-slate-600 resize-none mb-8"
              />

              <div className="mt-auto space-y-4">
                <button
                  type="submit"
                  disabled={comparing || !compareText.trim()}
                  className="w-full bg-brand text-slate-900 py-5 rounded-2xl font-bold text-xs uppercase tracking-widest hover:scale-[1.02] transition-all shadow-2xl shadow-brand/40 flex items-center justify-center gap-3 disabled:bg-slate-800 disabled:text-slate-500"
                >
                  {comparing ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Zap className="w-5 h-5 fill-slate-900" />
                  )}
                  {comparing ? "Neural Processing..." : "Run Benchmarking"}
                </button>
                <p className="text-slate-500 text-xs font-bold uppercase tracking-widest text-center">
                  One review · Three models · Independent predictions
                </p>
              </div>
            </form>
          </div>
        </div>

        <section className="space-y-4" aria-live="polite">
          <h2 className="flex gap-2 items-center text-2xl font-black text-slate-900">
            <BarChart3 className="text-brand"/> Aggregation Results
          </h2>
          {["basic","pro","vip"].map(tier=>results?.[tier] ?
            <TierResultCard key={tier} tier={tier} data={results[tier]} /> :
            <div key={tier} className="rounded-3xl border bg-white p-8 flex justify-between">
              <b className="uppercase">{tier}</b>
              <span className="text-slate-500">{comparing ? "Analyzing…" : "Awaiting a review"}</span>
            </div>)}
          <p className="text-xs text-slate-500">Model scores are not calibrated probabilities. HTTP time includes inference and network overhead.</p>
        </section>
      </div>
    </div>
  );
}
