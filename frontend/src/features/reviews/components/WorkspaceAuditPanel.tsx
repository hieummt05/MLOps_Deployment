"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
import { clsx } from "clsx";
import {
  Activity,
  CheckCircle2,
  Loader2,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";
export function WorkspaceAuditPanel({
  pendingCorrections,
  submitChanges,
  submittingChanges,
  fullHistory,
  handleCorrection,
}: Pick<
  HubController,
  | "pendingCorrections"
  | "submitChanges"
  | "submittingChanges"
  | "fullHistory"
  | "handleCorrection"
>) {
  return (
    <div className="bg-white p-10 rounded-3xl shadow-xl shadow-slate-100/50 border border-slate-50">
      <div className="flex items-center justify-between mb-10">
        <div className="flex items-center gap-4">
          <div className="bg-slate-900 p-3 rounded-2xl text-brand shadow-lg shadow-brand/10">
            <Users className="w-6 h-6" />
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight uppercase">
            Human-in-the-Loop Audit
          </h2>
        </div>
        {Object.keys(pendingCorrections).length > 0 && (
          <button
            onClick={submitChanges}
            disabled={submittingChanges}
            className="bg-brand text-slate-900 px-8 py-3 rounded-2xl font-black text-xs uppercase tracking-widest shadow-lg shadow-brand/20 hover:scale-105 transition-all flex items-center gap-2"
          >
            {submittingChanges ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Zap className="w-4 h-4 fill-slate-900" />
            )}
            Submit {Object.keys(pendingCorrections).length} Corrections
          </button>
        )}
      </div>

      <div className="max-h-[500px] overflow-y-auto pr-2 custom-scrollbar border border-slate-50 rounded-4xl">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-slate-50 sticky top-0 bg-white z-10">
              <th className="pb-6 pt-6 text-xs font-black text-slate-400 uppercase tracking-widest pl-6">
                Feedback Intelligence
              </th>
              <th className="pb-6 pt-6 text-xs font-black text-slate-400 uppercase tracking-widest">
                AI Status
              </th>
              <th className="pb-6 pt-6 text-xs font-black text-slate-400 uppercase tracking-widest">
                Confidence
              </th>
              <th className="pb-6 pt-6 text-xs font-black text-slate-400 uppercase tracking-widest text-center">
                Correct Sentiment
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-50">
            {fullHistory.map((item) => (
              <tr
                key={item.id}
                className={clsx(
                  "group transition-all",
                  pendingCorrections[item.id]
                    ? "bg-brand/5"
                    : "hover:bg-slate-50/50",
                )}
              >
                <td className="py-8 pr-10 pl-6">
                  <p className="text-sm font-bold text-slate-700 leading-relaxed mb-1 italic">
                    &quot;{item.text}&quot;
                  </p>
                  <p className="text-[11px] text-slate-400 font-black uppercase tracking-widest">
                    {new Date(item.timestamp).toLocaleString()} •{" "}
                    {item.model_version}
                  </p>
                </td>
                <td className="py-8">
                  <div className="flex flex-col gap-2">
                    <span
                      className={clsx(
                        "px-3 py-1 rounded-full text-xs font-black uppercase tracking-widest border w-fit",
                        item.sentiment === "positive"
                          ? "bg-teal-50 text-teal-600 border-teal-100"
                          : item.sentiment === "negative"
                            ? "bg-coral-50 text-coral-600 border-coral-100"
                            : "bg-indigo-50 text-indigo-600 border-indigo-100",
                      )}
                    >
                      {item.sentiment}
                    </span>
                    {item.sentiment_corrected && (
                      <div className="flex items-center gap-1.5 text-[11px] font-black text-brand uppercase">
                        <CheckCircle2 className="w-3 h-3" /> Audit:{" "}
                        {item.sentiment_corrected}
                      </div>
                    )}
                    {pendingCorrections[item.id] && (
                      <div className="flex items-center gap-1.5 text-[11px] font-black text-amber-500 uppercase animate-pulse">
                        <Zap className="w-3 h-3" /> Pending:{" "}
                        {pendingCorrections[item.id]}
                      </div>
                    )}
                  </div>
                </td>
                <td className="py-8 text-xs font-bold text-slate-500">
                  {item.confidence
                    ? `${(item.confidence * 100).toFixed(1)}%`
                    : "N/A"}
                </td>
                <td className="py-8">
                  <div className="flex justify-center gap-2">
                    <button
                      onClick={() => handleCorrection(item.id, "positive")}
                      className={clsx(
                        "p-3 rounded-2xl transition-all shadow-sm border",
                        pendingCorrections[item.id] === "positive"
                          ? "bg-teal-500 text-white border-teal-500 shadow-teal-200"
                          : "bg-white border-slate-100 text-slate-300 hover:border-teal-200 hover:text-teal-500",
                      )}
                    >
                      <TrendingUp className="w-5 h-5" />
                    </button>
                    <button
                      onClick={() => handleCorrection(item.id, "negative")}
                      className={clsx(
                        "p-3 rounded-2xl transition-all shadow-sm border",
                        pendingCorrections[item.id] === "negative"
                          ? "bg-coral-500 text-white border-coral-500 shadow-coral-200"
                          : "bg-white border-slate-100 text-slate-300 hover:border-coral-200 hover:text-coral-500",
                      )}
                    >
                      <TrendingUp className="w-5 h-5 rotate-180" />
                    </button>
                    <button
                      onClick={() => handleCorrection(item.id, "neutral")}
                      className={clsx(
                        "p-3 rounded-2xl transition-all shadow-sm border",
                        pendingCorrections[item.id] === "neutral"
                          ? "bg-indigo-500 text-white border-indigo-500 shadow-indigo-200"
                          : "bg-white border-slate-100 text-slate-300 hover:border-indigo-200 hover:text-indigo-500",
                      )}
                    >
                      <Activity className="w-5 h-5" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {fullHistory.length === 0 && (
          <div className="py-20 text-center text-slate-300 italic font-medium">
            No workspace predictions to audit yet.
          </div>
        )}
      </div>
    </div>
  );
}
