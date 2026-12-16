"use client";
import { serviceLinks } from "@/lib/serviceLinks";
import { clsx } from "clsx";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Database,
  Github,
  List,
  Loader2,
  Play,
  RefreshCw,
  Terminal,
  X,
} from "lucide-react";

import { TrainingUpload } from "./TrainingUpload";
import { useTraining } from "./hooks/useTraining";

export default function TrainingScreen() {
  const {
    user,
    authLoading,
    workspaceId,
    setWorkspaceId,
    workspace,
    canTrain,
    router,
    datasets,
    setDatasets,
    projects,
    setProjects,
    runs,
    setRuns,
    selectedDataset,
    setSelectedDataset,
    selectedTier,
    setSelectedTier,
    uploading,
    preview,
    setPreview,
    triggering,
    setTriggering,
    status,
    setStatus,
    loading,
    setLoading,
    viewingLogs,
    setViewingLogs,
    logs,
    setLogs,
    fetchingLogs,
    setFetchingLogs,
    fetchData,
    handleTrain,
    handleFetchLogs,
  } = useTraining();
  if (authLoading || loading)
    return (
      <div className="flex flex-col items-center justify-center h-[60vh]">
        <Loader2 className="w-12 h-12 text-brand animate-spin mb-4" />
        <p className="text-gray-500 font-medium italic">
          Synchronizing training state...
        </p>
      </div>
    );
  return (
    <div className="max-w-6xl mx-auto animate-in fade-in duration-500 pb-20">
      <div className="flex flex-wrap gap-3 justify-between items-end mb-10">
        <div>
          <h1 className="text-2xl sm:text-4xl font-black text-gray-900 flex items-center gap-3">
            <RefreshCw className="text-brand w-10 h-10" />
            Training <span className="text-brand">Management</span>
          </h1>
          <p className="text-gray-500 mt-2">
            Basic: full classifier · Pro and VIP: frozen encoder, new head · 50,000 base rows + one batch. Validation: 407 separate rows.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 items-center justify-end">
          <a
            href={serviceLinks.airflow}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-white border border-slate-200 px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-slate-50 transition-all"
          >
            <Activity className="w-4 h-4 text-emerald-500" /> Airflow UI
          </a>
          <a
            href={serviceLinks.actions}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-slate-900 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-slate-800 transition-all shadow-xl shadow-slate-200"
          >
            <Github className="w-4 h-4" /> GitHub Actions
          </a>
        </div>
      </div>
      {status && (
        <div
          className={clsx(
            "mb-10 p-6 rounded-2xl flex flex-wrap gap-3 items-center justify-between border",
            status.type === "success"
              ? "bg-emerald-50 text-emerald-700 border-emerald-100"
              : "bg-red-50 text-red-700 border-red-100",
          )}
        >
          <div className="flex flex-wrap items-center gap-4">
            {status.type === "success" ? (
              <CheckCircle2 className="w-6 h-6" />
            ) : (
              <AlertCircle className="w-6 h-6" />
            )}
            <span className="font-bold">{status.msg}</span>
          </div>
          <button
            onClick={() => setStatus(null)}
            className="text-sm opacity-50 font-bold"
          >
            Close
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
        <div className="min-w-0 lg:col-span-1 space-y-6">
          <div className="flex items-center gap-2 px-2">
            <Database className="w-5 h-5 text-brand" />
            <h2 className="text-xl font-bold text-gray-800 uppercase">
              Train Model
            </h2>
          </div>
          <div className="bg-white p-5 sm:p-8 rounded-[2.5rem] border border-slate-100 shadow-sm">
            <fieldset disabled={triggering} className="mb-8 min-w-0">
              <label className="block text-xs font-bold text-slate-500 uppercase mb-3">
                Additional training data
              </label>
              <div className="space-y-2">
                {datasets.map((ds) => (
                  <button type="button" aria-pressed={selectedDataset === ds.source}
                    key={ds.source}
                    onClick={() => {
                      setSelectedDataset(ds.source);
                      setPreview(null);
                    }}
                    className={clsx(
                      "w-full text-left p-4 rounded-xl border-2 cursor-pointer flex items-center justify-between",
                      selectedDataset === ds.source
                        ? "border-brand bg-brand/5"
                        : "border-slate-50 hover:border-slate-200 bg-slate-50/50",
                    )}
                  >
                    <div className="flex items-center gap-3">
                      <Database
                        className={clsx(
                          "w-5 h-5",
                          selectedDataset === ds.source
                            ? "text-brand"
                            : "text-slate-400",
                        )}
                      />
                      <div>
                        <p className="text-xs font-bold text-slate-900">
                          {ds.name}
                        </p>
                        <p className="text-xs text-brand-600 font-black mt-0.5">
                          {(ds.count || 0).toLocaleString()} records
                        </p>
                      </div>
                    </div>
                  </button>
                ))}
                {["admin","ai_engineer"].includes(user?.role || "") && (
                  <button type="button" disabled={triggering}
                    onClick={() => setSelectedDataset("upload")} aria-pressed={uploading}
                    className={clsx("w-full rounded-xl border-2 p-4 text-left text-xs font-bold",
                      uploading ? "border-brand bg-brand/5" : "border-slate-100")}>
                    Upload labeled CSV
                    <span className="block mt-1 font-normal">Use your rows instead of the 100 synthetic examples.</span>
                  </button>
                )}
                {["admin","ai_engineer"].includes(user?.role || "") && (
                  <button type="button" disabled={triggering}
                    onClick={() => setSelectedDataset("workspace")} aria-pressed={workspace}
                    aria-expanded={workspace} aria-controls="workspace-data"
                    className={clsx("w-full rounded-xl border-2 p-4 text-left text-xs font-bold",
                      workspace ? "border-brand bg-brand/5" : "border-slate-100")}>
                    Workspace Dataset
                    <span className="block mt-1 font-normal">Train with reviews confirmed in Monitoring.</span>
                  </button>
                )}
                {workspace && (
                  <div id="workspace-data" className="space-y-3 rounded-xl bg-slate-50 p-3">
                    <div className="space-y-2 text-xs leading-relaxed text-slate-700">
                      <strong>At least 100 eligible, human-reviewed comments</strong>
                      <p>In Monitoring → Human-in-the-Loop Audit, check each emotion, correct it if needed and click Confirm.
                        Select Submit Reviews → New dataset or Add to existing. Save each round to the same dataset to reach 100.</p>
                      <p>Choose the workspace and batch below, then preview. At least 100 must remain after removing
                        duplicates and matches with the 50K, validation and test sets. Only submit data approved for the shared model.</p>
                    </div>
                    <label className="block text-xs font-bold text-slate-700">Select Workspace
                      <select value={workspaceId || ""} disabled={triggering}
                        onChange={e => { setPreview(null); setWorkspaceId(Number(e.target.value)); }}
                        className="mt-2 block w-full min-w-0 rounded-xl border border-slate-200 bg-white p-3">
                        <option value="">Select Workspace…</option>
                        {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                      </select>
                    </label>
                    {workspaceId > 0 && <TrainingUpload key={workspaceId + ":" + selectedTier}
                      project={workspaceId} tier={selectedTier} preview={preview}
                      onChange={setPreview} disabled={triggering} />}
                  </div>
                )}
                {uploading && <TrainingUpload key={selectedTier}
                  tier={selectedTier} preview={preview}
                  onChange={setPreview} disabled={triggering} />}
              </div>
            </fieldset>
            <div className="mb-8">
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-3">
                Select Model Architecture (Tier)
              </label>
              <div className="grid grid-cols-2 gap-2">
                {[
                  { id: "basic", name: "Basic" }, {id:"pro",name:"Pro"}, {id:"vip",name:"VIP"},
                ].map((tier) => (
                  <button type="button" disabled={triggering} aria-pressed={selectedTier === tier.id}
                    key={tier.id}
                    onClick={() => setSelectedTier(tier.id)}
                    className={clsx(
                      "p-3 rounded-xl border-2 cursor-pointer text-center transition-all",
                      selectedTier === tier.id
                        ? "border-brand bg-brand/5"
                        : "border-slate-50 bg-slate-50",
                    )}
                  >
                    <p className="text-xs font-bold uppercase">{tier.name}</p>
                  </button>
                ))}
              </div>
            </div>
            <button
              onClick={handleTrain}
              disabled={triggering || !canTrain || !["admin","ai_engineer"].includes(user?.role || "") || runs.some(r => ["queued","running"].includes(r.status))}
              className="disabled:cursor-not-allowed disabled:opacity-50 w-full bg-slate-900 text-white py-4 rounded-2xl font-bold text-md flex items-center justify-center gap-3"
            >
              {triggering ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Play className="w-5 h-5 fill-white" />
              )}
              TRIGGER TRAINING
            </button>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center gap-2 px-2">
            <List className="w-5 h-5 text-brand" />
            <h2 className="text-xl font-bold text-gray-800 uppercase">
              Training History
            </h2>
          </div>
          <div className="bg-white rounded-[2.5rem] border border-slate-100 shadow-sm overflow-hidden">
            <div className="max-h-[600px] overflow-auto">
              <table className="min-w-[640px] w-full text-left">
                <thead className="sticky top-0 bg-slate-50 text-slate-400 text-xs font-bold uppercase tracking-widest z-10">
                  <tr>
                    <th className="px-8 py-4">Pipeline Run</th>
                    <th className="px-8 py-4">Status</th>
                    <th className="px-8 py-4">Timestamp</th>
                    <th className="px-8 py-4 text-right">Logs</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {runs.map((run) => (
                    <tr
                      key={run.id}
                      className="hover:bg-slate-50/30 transition-colors"
                    >
                      <td className="px-8 py-5">
                        <p className="text-sm font-bold text-slate-900">
                          {run.type}
                        </p>
                        <p className="text-xs text-slate-500 mt-0.5 break-all">
                          {run.details}
                          {"conf" in run.raw && run.raw.conf?.upload && run.status === "success" &&
                            <a href={"/admin/registry?tier="+run.raw.conf.tier} className="block text-emerald-700">Review in Model Hub ↗</a>}
                          {"conf" in run.raw && run.raw.conf?.run_id && <a className="block text-emerald-700" href={serviceLinks.mlflow+"#/experiments/3/runs/"+run.raw.conf.run_id} target="_blank" rel="noreferrer">MLflow run ↗</a>}
                        </p>
                      </td>
                      <td className="px-8 py-5">
                        <span
                          className={clsx(
                            "px-3 py-1 rounded-full text-xs font-bold uppercase",
                            run.status === "success" ||
                              run.status === "completed"
                              ? "bg-emerald-100 text-emerald-700"
                              : run.status === "failed"
                                ? "bg-red-100 text-red-700"
                                : "bg-amber-100 text-amber-700",
                          )}
                        >
                          {run.status}
                        </span>
                      </td>
                      <td className="px-8 py-5 text-xs font-bold text-slate-400">
                        {new Date(run.time || Date.now()).toLocaleString()}
                      </td>
                      <td className="px-8 py-5 text-right">
                        <button
                          onClick={() => handleFetchLogs(run)}
                          className="text-brand hover:underline font-bold text-xs uppercase"
                        >
                          {run.type.includes("GitHub")
                            ? "View on GitHub"
                            : "View Logs"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {viewingLogs && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-[100] flex items-center justify-center p-6">
          <div className="bg-white w-full max-w-4xl rounded-[2.5rem] flex flex-col max-h-[80vh] overflow-hidden shadow-2xl">
            <div className="p-8 border-b border-slate-100 flex flex-wrap gap-3 justify-between items-center">
              <div className="flex items-center gap-3">
                <Terminal className="text-brand w-6 h-6" />
                <h2 className="text-xl font-bold text-slate-800">
                  Pipeline Execution Logs
                </h2>
              </div>
              <button
                onClick={() => setViewingLogs(null)}
                className="p-2 hover:bg-slate-100 rounded-full transition-colors"
              >
                <X className="w-6 h-6 text-slate-400" />
              </button>
            </div>
            <div className="flex-1 p-5 sm:p-8 bg-slate-900 overflow-auto font-mono text-xs text-slate-300 leading-relaxed">
              {fetchingLogs ? (
                <div className="flex items-center gap-3">
                  <Loader2 className="w-4 h-4 animate-spin" /> Fetching latest
                  logs from cluster...
                </div>
              ) : (
                <pre className="whitespace-pre-wrap">
                  {logs || "No log data available for this run."}
                </pre>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
