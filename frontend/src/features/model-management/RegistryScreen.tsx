"use client";
import { useEffect, useState } from "react";
import { serviceLinks } from "@/lib/serviceLinks";
import { formatPercent } from "@/lib/formatters/metrics";
import { clsx } from "clsx";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Layers,
  Loader2,
  Settings,
  ShieldCheck,
  Zap,
} from "lucide-react";

import { useRegistry } from "./hooks/useRegistry";

export default function RegistryScreen() {
  const {
    user,
    authLoading,
    router,
    models: allModels, active,
    setModels,
    runs,
    setRuns,
    deploying,
    setDeploying,
    status,
    setStatus,
    loading,
    setLoading,
    fetchData,
    handleDeploy,
  } = useRegistry();
  const [tier,setTier]=useState("basic");
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("tier");
    if (requested === "pro" || requested === "vip") setTier(requested);
  }, []);
  const models=allModels.filter(m=>m.name.toLowerCase().endsWith(tier));
  if (authLoading || loading)
    return (
      <div className="flex flex-col items-center justify-center h-[60vh]">
        <Loader2 className="w-12 h-12 text-brand animate-spin mb-4" />
        <p className="text-gray-500 font-medium italic">
          Retrieving model registry...
        </p>
      </div>
    );
  return (
    <div className="max-w-[1400px] mx-auto animate-in fade-in duration-500 pb-20 px-4">
      <div className="flex flex-col md:flex-row flex-wrap justify-between items-start md:items-end mb-12 gap-6">
        <div>
          <h1 className="text-2xl sm:text-4xl font-black text-gray-900 flex items-center gap-3">
            <Layers className="text-brand w-10 h-10" />
            Model <span className="text-brand">Registry</span>
          </h1>
          <p className="text-gray-500 mt-2 font-medium">
            Shared 50K models · Production changes after live verification.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 items-center justify-end">
          <a
            href={serviceLinks.evidently}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-white border border-slate-200 px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-slate-50 transition-all shadow-sm"
          >
            <Activity className="w-4 h-4 text-emerald-500" /> Evidently
          </a>
          <a
            href={serviceLinks.actions}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-slate-900 text-white px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-slate-800 transition-all shadow-xl shadow-slate-200"
          >
            <Zap className="w-4 h-4 text-brand" /> CI/CD Actions
          </a>
          <a
            href={serviceLinks.mlflow}
            rel="noopener noreferrer"
            target="_blank"
            className="bg-white border border-slate-200 px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 hover:bg-slate-50 transition-all shadow-sm"
          >
            <Settings className="w-4 h-4" /> MLflow UI
          </a>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 mb-6">{["basic","pro","vip"].map(t=><button key={t} aria-pressed={t===tier} onClick={()=>setTier(t)} className={clsx("px-6 py-2 font-bold rounded-xl uppercase",t===tier?"bg-slate-900 text-white":"bg-white")}>{t}</button>)}</div>
      {status && (
        <div
          className={clsx(
            "mb-10 p-6 rounded-2xl flex flex-wrap gap-3 items-center justify-between border animate-in slide-in-from-top",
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
            className="text-sm opacity-50 font-bold uppercase"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-10">
        <section className="lg:col-span-3 space-y-6">
          <div className="flex items-center gap-2 px-2">
            <ShieldCheck className="w-5 h-5 text-brand" />
            <h2 className="text-xl font-bold text-gray-800 uppercase">
              Version Control
            </h2>
          </div>
          {models.length > 0 && !models.some(m => m.current_stage === "Production") && (
            <p className="px-3 text-sm text-slate-600">
              No active 50K version detected. Check the serving endpoint before promoting.
              Open MLflow UI for the 50K registry.
            </p>
          )}
          <div className="bg-white rounded-[2.5rem] border border-slate-100 shadow-sm overflow-hidden h-[650px] flex flex-col">
            <div className="overflow-auto flex-1">
              <table className="min-w-[640px] w-full text-left">
                <thead className="sticky top-0 bg-slate-50 text-slate-400 text-xs font-bold uppercase tracking-widest z-10">
                  <tr>
                    <th className="px-3 py-4">Version</th>
                    <th className="px-3 py-4">Intelligence Metrics</th>
                    <th className="px-3 py-4">Stage</th>
                    <th className="px-3 py-4 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {models.map((model) => (
                    <tr
                      key={`${model.name}-${model.version}`}
                      className="hover:bg-slate-50/30 transition-colors"
                    >
                      <td className="px-3 py-6">
                        <div className="flex flex-wrap items-center gap-4">
                          <div className="w-12 h-12 bg-slate-900 rounded-2xl flex items-center justify-center text-xs font-bold text-brand shadow-lg">
                            {model.name.toLowerCase().includes("basic") ? "LR" : tier==="pro" ? "FT" : "DBT"}
                          </div>
                          <div>
                            <p className="text-base font-semibold text-slate-900 tracking-tight">
                              v{model.version} · {model.name
                                .replace("Sentiment_", "")
                                .replace("_Model", "")}{" "}
                              Tier
                            </p>
                            <p className="text-xs font-bold text-slate-400 uppercase tracking-[0.2em]">
                              {model.name.toLowerCase().includes("basic") ? "Logistic Regression" : tier==="pro" ? "FastText-style" : "DistilBERT"}
                            </p>
                            {model.upload && (
                              <div className="mt-2 text-xs text-slate-600 break-words max-w-xs">
                                <p>50K + {model.upload.accepted} {model.upload.batch ? "reviewed · Workspace #" + model.upload.workspace_id + " / " + model.upload.batch : "CSV"} · SHA-256 <code title={model.upload.file_sha}>{model.upload.file_sha.slice(0,12)}</code></p>
                                <p>Gate vs v{model.compared_to}: {model.gate_failures?.length ? "Failed · "+model.gate_failures.join(", ") : "Passed"}</p>
                                <a className="text-emerald-700" target="_blank" rel="noreferrer" href={serviceLinks.mlflow+"#/experiments/3/runs/"+model.run_id}>View MLflow run ↗</a>
                              </div>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="px-3 py-6">
                        <div className="flex gap-8 text-xs">
                          {model.metrics ? (
                            <>
                              <div className="flex flex-col">
                                <span className="text-slate-400 text-[11px] uppercase font-bold mb-1">
                                  Accuracy
                                </span>
                                <span className="font-black text-slate-900 text-sm">
                                  {formatPercent(model.metrics.accuracy)}
                                </span>
                              </div>
                              <div className="flex flex-col">
                                <span className="text-slate-400 text-[11px] uppercase font-bold mb-1">
                                  Macro-F1
                                </span>
                                <span className="font-black text-slate-900 text-sm">
                                  {formatPercent(model.metrics.f1)}
                                </span>
                              </div>
                              <div className="flex flex-col">
                                <span className="text-slate-400 text-[11px] uppercase font-bold mb-1">
                                  Latency
                                </span>
                                <span className="font-black text-slate-900 text-sm">
                                  {model.metrics.latency == null ? "—" : `${model.metrics.latency} ms`}
                                </span>
                              </div>
                            </>
                          ) : (
                            <span className="text-slate-400 italic">
                              No metrics
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-6">
                        <span
                          className={clsx(
                            "px-4 py-1.5 rounded-full text-xs font-bold uppercase tracking-widest border",
                            model.current_stage === "Production"
                              ? "bg-teal-50 text-teal-600 border-teal-100"
                              : model.current_stage === "Staging"
                                ? "bg-amber-50 text-amber-600 border-amber-100"
                                : "bg-slate-50 text-slate-500 border-slate-100",
                          )}
                        >
                          {model.current_stage || "None"}
                        </span>
                      </td>
                      <td className="px-3 py-6 text-right">
                        {model.current_stage === "Production" ? (
                          <div className="bg-teal-500 text-white p-2 rounded-xl inline-flex shadow-lg shadow-teal-100">
                            <ShieldCheck className="w-5 h-5" />
                          </div>
                        ) : (
                          <button
                            onClick={() =>
                              handleDeploy(model.version, model.name)
                            }
                            disabled={!!deploying || !models.some(m=>m.current_stage==="Production") || !["Candidate","Rollback"].includes(model.current_stage) || active || !["admin","ai_engineer"].includes(user?.role || "")}
                            className="bg-brand text-slate-900 p-3 rounded-xl hover:scale-110 transition-all disabled:bg-slate-100 disabled:text-slate-300 shadow-xl shadow-brand/20"
                          >
                            {deploying === model.version ? (
                              <Loader2 className="w-5 h-5 animate-spin" />
                            ) : (
                              <span className="text-xs">{model.current_stage==="Rollback"?"Rollback":model.current_stage==="Candidate"?"Promote":model.current_stage}</span>
                            )}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section className="lg:col-span-2 space-y-6">
          <div className="flex items-center gap-2 px-2">
            <Activity className="w-5 h-5 text-brand" />
            <h2 className="text-xl font-bold text-gray-800 uppercase tracking-tight">
              Deploy History
            </h2>
          </div>
          <div className="bg-white rounded-[2.5rem] border border-slate-100 shadow-sm overflow-hidden h-[650px] flex flex-col">
            <div className="overflow-auto flex-1">
              <table className="min-w-[640px] w-full text-left">
                <thead className="sticky top-0 bg-slate-50 text-slate-400 text-xs font-bold uppercase tracking-widest z-10">
                  <tr>
                    <th className="px-3 py-4">Pipeline</th>
                    <th className="px-3 py-4">Status</th>
                    <th className="px-3 py-4 text-right">Link</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {runs.length > 0 ? (
                    runs.map((run) => (
                      <tr
                        key={run.id}
                        className="hover:bg-slate-50/30 transition-colors group"
                      >
                        <td className="px-3 py-5">
                          <p className="text-sm font-bold text-slate-900 line-clamp-1">
                            {run.details}
                          </p>
                          <p className="text-xs text-slate-400 mt-1 uppercase font-bold">
                            {new Date(run.time).toLocaleString()}
                          </p>
                        </td>
                        <td className="px-3 py-5">
                          <span
                            className={clsx(
                              "px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-tighter border",
                              run.status === "success" ||
                                run.status === "completed"
                                ? "bg-teal-50 text-teal-600 border-teal-100"
                                : run.status === "failed"
                                  ? "bg-rose-50 text-rose-600 border-rose-100"
                                  : "bg-amber-50 text-amber-600 border-amber-100",
                            )}
                          >
                            {run.status}
                          </span>
                        </td>
                        <td className="px-3 py-5 text-right">
                          <a
                            href={run.raw?.html_url}
                            target="_blank"
                            className="bg-slate-50 text-slate-400 p-2 rounded-lg hover:bg-brand hover:text-white transition-all inline-flex"
                          >
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td
                        colSpan={3}
                        className="py-20 text-center text-slate-300 italic font-medium"
                      >
                        No deployment history found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
