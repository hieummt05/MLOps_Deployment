"use client";
import { useState } from "react";
import { type Emotion, EMOTIONS, emotionName, emotionStyle } from "@/types/domain";

import type { HubController } from "@/features/hub/hooks/useHubController";
import { clsx } from "clsx";
import {
  CheckCircle2,
  Loader2,
  Users,
  Zap,
} from "lucide-react";
import { useLogPage } from "../hooks/useLogPage";
import { Pagination } from "./Pagination";
function ReviewDecision({initial, pending, confirm}: {
  initial?: Emotion | null;
  pending?: string;
  confirm: (label: string) => void;
}) {
  const [draft, setDraft] = useState("");
  const label = EMOTIONS.find(value => value === (draft || pending || initial));
  return (
    <div className="flex flex-wrap justify-center gap-2">
      <select aria-label="Correct emotion" value={label || ""}
        className="p-3 rounded-xl border border-slate-200 text-xs"
        onChange={e => {
          setDraft(e.target.value);
          if (pending) confirm("");
        }}>
        <option disabled value="">Choose emotion</option>
        {EMOTIONS.map(value => <option key={value} value={value}>{emotionName(value)}</option>)}
      </select>
      <button type="button" disabled={!label}
        onClick={() => confirm(pending ? "" : label!)}
        className="rounded-xl border border-emerald-200 px-3 py-2 text-xs font-bold text-emerald-700 disabled:opacity-50">
        {pending ? "Undo" : label ? "Confirm " + emotionName(label) : "Confirm"}
      </button>
    </div>
  );
}

export function WorkspaceAuditPanel({
  pendingCorrections,
  submitChanges,
  submittingChanges,
  source, activeProject,
  handleCorrection,
}: Pick<
  HubController,
  | "pendingCorrections"
  | "submitChanges"
  | "submittingChanges"
  | "activeProject" | "source"
  | "handleCorrection"
>) {
  const {rows: fullHistory, pagination} = useLogPage(activeProject?.id, "monitoring", "all", "all", source);
  return (
    <div className="bg-white p-5 sm:p-10 rounded-3xl shadow-xl shadow-slate-100/50 border border-slate-50">
      <div className="flex flex-wrap gap-4 items-center justify-between mb-10">
        <div className="flex flex-wrap items-center gap-4">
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
            Submit {Object.keys(pendingCorrections).length} Reviews
          </button>
        )}
      </div>

      <p className="mb-4 text-sm text-slate-600">
        Read each review, correct its emotion if needed, then click Confirm. Submit confirmed reviews
        under the same batch name across sessions. Workspace Training requires 100 eligible reviews.
      </p>
      <Pagination {...pagination} />
      <div className="max-h-[500px] overflow-y-auto pr-2 custom-scrollbar border border-slate-50 rounded-4xl">
        <table className="min-w-[640px] w-full min-w-[700px] text-left">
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
                Correct emotion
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
                  <p className="text-sm font-bold text-slate-700 leading-relaxed mb-1 italic break-words whitespace-pre-wrap">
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
                        item.emotion ? emotionStyle[item.emotion] : "bg-slate-100 text-slate-500",
                      )}
                    >
                      {emotionName(item.emotion)}
                    </span>
                    {item.emotion_corrected && (
                      <div className="flex items-center gap-1.5 text-[11px] font-black text-brand uppercase">
                        <CheckCircle2 className="w-3 h-3" /> {item.audit_batch ? "Verified · " + item.audit_batch + ": " : "Correction: "}
                        {item.emotion_corrected}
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
                  {typeof item.confidence === "number"
                    ? `${(item.confidence * 100).toFixed(1)}%`
                    : "N/A"}
                </td>
                <td className="py-8">
                  <ReviewDecision key={item.text} initial={item.emotion_corrected ?? item.emotion}
                    pending={pendingCorrections[item.id]} confirm={label => handleCorrection(item.id, label, item.review_sha)} />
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
