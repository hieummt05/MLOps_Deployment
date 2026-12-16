"use client";
import { useEffect, useState } from "react";
import { Database, FolderPlus, Loader2 } from "lucide-react";
import { auditDatasets, type AuditDataset } from "@/features/reviews/api";
import { apiErrorMessage } from "@/lib/api/client";

import type { HubController } from "../hooks/useHubController";
export function AuditBatchModal({
  pendingCorrections,
  activeProject,
  auditBatchName,
  setAuditBatchName,
  setShowAuditModal,
  submitAuditBatch,
  submittingChanges,
}: Pick<
  HubController,
  | "pendingCorrections"
  | "activeProject"
  | "auditBatchName"
  | "setAuditBatchName"
  | "setShowAuditModal"
  | "submitAuditBatch"
  | "submittingChanges"
>) {
  const [mode, setMode] = useState<"create" | "append">("create");
  const [datasets, setDatasets] = useState<AuditDataset[]>([]);
  const [selected, select] = useState("");
  const [reload, retry] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const projectId = activeProject?.id;
  useEffect(() => {
    if (!projectId) return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    auditDatasets(projectId, controller.signal)
      .then(({data}) => { if (!controller.signal.aborted) setDatasets(data); })
      .catch(err => {
        if (!controller.signal.aborted) setError(apiErrorMessage(err, "Could not load datasets."));
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [projectId, reload]);

  if (!activeProject) return null;
  const adding = mode === "append";
  const target = datasets.find(d => d.name === selected);
  const name = adding ? target?.name : auditBatchName.trim();
  const conflict = !adding && datasets.some(d => d.name === name);
  const count = Object.keys(pendingCorrections).length;
  const invalid = loading || !!error || conflict || !name || !count || submittingChanges;
  const field = "mt-2 block w-full min-w-0 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm font-medium text-slate-900 focus:ring-2 focus:ring-brand";

  return (
    <div className="fixed inset-0 z-[110] flex items-center justify-center bg-slate-900/80 p-4 backdrop-blur-sm">
      <form role="dialog" aria-modal="true" aria-labelledby="save-title"
        onSubmit={event => { event.preventDefault(); if (!invalid && name) void submitAuditBatch(mode, name); }}
        className="w-full max-w-lg max-h-[90dvh] overflow-y-auto rounded-3xl bg-white p-5 sm:p-8 shadow-2xl">
        <p className="break-words text-xs font-bold text-emerald-700">{activeProject.name}</p>
        <h2 id="save-title" className="mt-1 text-2xl font-black tracking-tight text-slate-900">Save confirmed reviews</h2>
        <p className="mt-2 text-sm text-slate-600">{count} confirmed {count === 1 ? "review" : "reviews"}. Saving does not start training.</p>
        <fieldset disabled={submittingChanges} className="mt-6 min-w-0 space-y-4">
          <legend className="sr-only">Save destination</legend>
          <div className="grid grid-cols-2 gap-1 rounded-2xl bg-slate-100 p-1">
            {(["create", "append"] as const).map(value => {
              const Icon = value === "create" ? FolderPlus : Database;
              return <button key={value} type="button" aria-pressed={mode === value} onClick={() => setMode(value)}
                className={"flex items-center justify-center gap-2 rounded-xl px-2 py-3 text-xs font-bold " +
                  (mode === value ? "bg-white text-emerald-800 shadow-sm" : "text-slate-600")}>
                <Icon aria-hidden className="hidden h-4 w-4 sm:block" />
                {value === "create" ? "New dataset" : "Add to existing"}
              </button>;
            })}
          </div>
          {loading ? <p role="status">Loading datasets…</p> : error ? (
            <p role="alert" className="text-sm text-red-700">{error} <button type="button" className="underline" onClick={() => retry(n => n+1)}>Retry</button></p>
          ) : adding ? (
            datasets.length === 0 ? <p className="text-sm text-slate-600">No saved datasets in this workspace. Choose New dataset to create the first one.</p> :
            <label className="block text-sm font-bold">Existing dataset
              <select className={field} value={selected} onChange={e => select(e.target.value)} required>
                <option value="">Choose a dataset…</option>
                {datasets.map(d => <option key={d.name} value={d.name}>{d.name} · {d.count} reviewed</option>)}
              </select>
            </label>
          ) : (
            <label className="block text-sm font-bold">Dataset name
              <input type="text" maxLength={100} value={auditBatchName} required
                onChange={e => setAuditBatchName(e.target.value)} placeholder="e.g. Q2_Feedback_Audited" className={field} />
            </label>
          )}
          {conflict && <p role="alert" className="text-sm text-red-700">Dataset already exists. Select Add to existing or choose another name.</p>}
          <div className="rounded-xl bg-emerald-50 p-3 text-xs leading-relaxed text-emerald-900" aria-live="polite">
            {adding && target && <p className="font-bold">{target.count} saved · {Math.max(0,250-target.count)} spaces left</p>}
            Duplicates are skipped. Each dataset holds up to 250 reviews. Training requires 100 eligible reviews in one dataset after screening.
          </div>
          <div className="flex items-center gap-3 pt-2">
            <button type="button" onClick={() => setShowAuditModal(false)} className="flex-1 py-3 text-sm font-bold text-slate-600">Cancel</button>
            <button type="submit" disabled={invalid}
              className="flex flex-[2] items-center justify-center gap-2 rounded-xl bg-brand px-2 py-3 text-sm font-bold text-slate-900 disabled:opacity-50">
              {submittingChanges && <Loader2 className="h-4 w-4 animate-spin" />}
              {adding ? "Add reviews" : "Create dataset"}
            </button>
          </div>
        </fieldset>
      </form>
    </div>
  );
}
