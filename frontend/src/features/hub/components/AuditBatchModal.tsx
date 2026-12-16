"use client";
import { Loader2, ShieldCheck, Sparkles } from "lucide-react";

import type { HubController } from "../hooks/useHubController";
export function AuditBatchModal({
  pendingCorrections,
  auditBatchName,
  setAuditBatchName,
  setShowAuditModal,
  submitAuditBatch,
  submittingChanges,
}: Pick<
  HubController,
  | "pendingCorrections"
  | "auditBatchName"
  | "setAuditBatchName"
  | "setShowAuditModal"
  | "submitAuditBatch"
  | "submittingChanges"
>) {
  return (
    <div className="fixed inset-0 bg-slate-900/80 backdrop-blur-sm z-[110] flex items-center justify-center p-6 animate-in fade-in duration-300">
      <div className="bg-white w-full max-w-md rounded-5xl p-10 shadow-2xl relative overflow-hidden border border-slate-100">
        <div className="absolute top-0 right-0 p-4 opacity-5 bg-brand rounded-bl-[3rem]">
          <Sparkles className="w-20 h-20" />
        </div>
        <h2 className="text-2xl font-black text-slate-900 mb-2 tracking-tight uppercase">
          Consolidate Audit
        </h2>
        <p className="text-xs font-medium text-slate-500 mb-8">
          Save {Object.keys(pendingCorrections).length} confirmed reviews. Reuse a batch name to add more.
          This saves your reviews without starting training.
        </p>

        <div className="space-y-6 relative z-10">
          <div>
            <label className="block text-xs font-black text-slate-400 uppercase tracking-widest mb-3">
              Dataset Name (Tag)
            </label>
            <input
              type="text" maxLength={100}
              value={auditBatchName}
              onChange={(e) => setAuditBatchName(e.target.value)}
              placeholder="e.g. Q2_Feedback_Audited"
              className="w-full px-6 py-4 bg-slate-50 border border-slate-100 rounded-2xl outline-none font-bold text-sm focus:ring-2 focus:ring-brand"
            />
          </div>

          <div className="pt-4 flex gap-3">
            <button
              onClick={() => setShowAuditModal(false)}
              className="flex-1 py-4 rounded-2xl font-black text-xs uppercase text-slate-400 hover:bg-slate-50 transition-all"
            >
              Discard
            </button>
            <button
              onClick={submitAuditBatch}
              disabled={submittingChanges || !auditBatchName.trim()}
              className="flex-[2] bg-brand text-slate-900 py-4 rounded-2xl font-black text-xs uppercase tracking-widest hover:scale-105 transition-all shadow-xl shadow-brand/20 flex items-center justify-center gap-2"
            >
              {submittingChanges ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <ShieldCheck className="w-4 h-4" />
              )}{" "}
              Commit to Training
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
