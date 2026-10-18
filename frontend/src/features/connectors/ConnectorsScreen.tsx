"use client";
import { clsx } from "clsx";
import {
  AlertCircle,
  ArrowRight,
  Bell,
  CheckCircle2,
  Code,
  Copy,
  Eye,
  EyeOff,
  Loader2,
  RefreshCw,
  Smartphone,
  Trash2,
} from "lucide-react";

import { useConnectors } from "./hooks/useConnectors";

export default function ConnectorsScreen() {
  const {
    user,
    authLoading,
    activeProject,
    setActiveProject,
    router,
    searchParams,
    activeTab,
    setActiveTab,
    loading,
    setLoading,
    submitting,
    setSubmitting,
    status,
    setStats,
    syncing,
    setSyncing,
    showApiKey,
    setShowApiKey,
    sources,
    setSources,
    newAppId,
    setNewAppId,
    newPlatform,
    setNewPlatform,
    alerts,
    setAlerts,
    fullProject,
    setFullProject,
    currentMode,
    webhookUrl,
    webhookExample,
    copyToClipboard,
    fetchData,
    handleAddSource,
    handleChangeMode,
    handleSync,
    setStrategy,
    handleDeleteSource,
    handleTestPayload,
    handleDeleteAlert,
  } = useConnectors();
  if (
    authLoading ||
    (loading && !sources.length && !alerts.length && currentMode === "NONE")
  ) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh]">
        <Loader2 className="w-12 h-12 text-brand animate-spin mb-4" />
        <p className="text-gray-500 font-medium italic">Configuring hub...</p>
      </div>
    );
  }
  if (currentMode === "NONE") {
    return (
      <div className="max-w-4xl mx-auto py-20 px-4 animate-in fade-in duration-700">
        <div className="text-center mb-16">
          <h1 className="text-5xl font-black text-slate-900 mb-4 tracking-tight">
            Strategy Required
          </h1>
          <p className="text-slate-500 text-lg font-medium">
            Select how to monitor{" "}
            <span className="text-brand font-bold">{activeProject?.name}</span>
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <button
            onClick={() => setStrategy("crawler")}
            className="group p-10 bg-white border-2 border-slate-100 rounded-[3.5rem] text-left hover:border-brand transition-all hover:shadow-2xl"
          >
            <Smartphone className="w-12 h-12 text-emerald-500 mb-6" />
            <h3 className="text-2xl font-semibold text-slate-900 mb-2">
              Public App
            </h3>
            <p className="text-slate-500 text-sm">
              Monitor Google Play or App Store reviews automatically.
            </p>
          </button>
          <button
            onClick={() => setStrategy("webhook")}
            className="group p-10 bg-white border-2 border-slate-100 rounded-[3.5rem] text-left hover:border-brand transition-all hover:shadow-2xl"
          >
            <Code className="w-12 h-12 text-blue-500 mb-6" />
            <h3 className="text-2xl font-semibold text-slate-900 mb-2">
              Custom / API
            </h3>
            <p className="text-slate-500 text-sm">
              Push data from your own systems via secure Webhook.
            </p>
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="max-w-6xl mx-auto animate-in fade-in duration-500 pb-20 px-4">
      <div className="mb-10 flex flex-col md:flex-row justify-between items-start md:items-end gap-6">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <span
              className={clsx(
                "px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-widest",
                currentMode === "CRAWLER"
                  ? "bg-emerald-100 text-emerald-700"
                  : "bg-blue-100 text-blue-700",
              )}
            >
              {currentMode} MODE ACTIVE
            </span>
            <button
              onClick={handleChangeMode}
              className="text-[11px] font-bold text-slate-400 hover:text-red-500 uppercase tracking-widest transition-colors"
            >
              Change Mode
            </button>
          </div>
          <h1 className="text-4xl font-black text-gray-900 flex items-center gap-3">
            Automation Hub
          </h1>
        </div>

        <div className="flex items-center gap-4">
          <button
            onClick={() => router.push("/")}
            className="bg-slate-900 text-white px-6 py-3 rounded-2xl font-bold text-xs uppercase tracking-widest hover:bg-slate-800 transition-all flex items-center gap-2 shadow-xl shadow-slate-200"
          >
            Apply & Finish <ArrowRight className="w-4 h-4" />
          </button>
          <div className="flex bg-slate-100 p-1.5 rounded-2xl gap-1">
            {currentMode === "CRAWLER" && (
              <button
                onClick={() => setActiveTab("crawlers")}
                className={clsx(
                  "px-5 py-2 rounded-xl font-bold text-xs transition-all",
                  activeTab === "crawlers"
                    ? "bg-white shadow-sm"
                    : "text-slate-500",
                )}
              >
                Crawler
              </button>
            )}
            {currentMode === "WEBHOOK" && (
              <button
                onClick={() => setActiveTab("webhooks")}
                className={clsx(
                  "px-5 py-2 rounded-xl font-bold text-xs transition-all",
                  activeTab === "webhooks"
                    ? "bg-white shadow-sm"
                    : "text-slate-500",
                )}
              >
                Webhook
              </button>
            )}
            <button
              onClick={() => setActiveTab("alerts")}
              className={clsx(
                "px-5 py-2 rounded-xl font-bold text-xs transition-all",
                activeTab === "alerts"
                  ? "bg-white shadow-sm"
                  : "text-slate-500",
              )}
            >
              Alerts
            </button>
          </div>
        </div>
      </div>

      {status && (
        <div
          className={clsx(
            "mb-10 p-6 rounded-2xl flex items-center justify-between border animate-in slide-in-from-top",
            status.type === "success"
              ? "bg-emerald-50 text-emerald-700 border-emerald-100"
              : "bg-red-50 text-red-700 border-red-100",
          )}
        >
          <div className="flex items-center gap-4">
            {status.type === "success" ? (
              <CheckCircle2 className="w-6 h-6" />
            ) : (
              <AlertCircle className="w-6 h-6" />
            )}
            <span className="font-bold">{status.msg}</span>
          </div>
          <button
            onClick={() => setStats(null)}
            className="text-sm opacity-50 hover:opacity-100 uppercase font-bold"
          >
            Dismiss
          </button>
        </div>
      )}

      {activeTab === "crawlers" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
          <div className="lg:col-span-1">
            <div className="bg-white p-8 rounded-[2.5rem] border border-slate-100 shadow-sm">
              <h2 className="text-xl font-bold text-gray-800 mb-6">
                Register App
              </h2>
              <form onSubmit={handleAddSource} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">
                    Platform
                  </label>
                  <select
                    value={newPlatform}
                    onChange={(e) => setNewPlatform(e.target.value)}
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-100 rounded-xl font-bold text-sm"
                  >
                    <option>Google Play</option>
                    <option>App Store</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">
                    Application ID
                  </label>
                  <input
                    type="text"
                    value={newAppId}
                    onChange={(e) => setNewAppId(e.target.value)}
                    placeholder="e.g. com.spotify.music"
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-100 rounded-xl font-bold text-sm"
                    required
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full bg-brand text-white py-4 rounded-2xl font-bold text-xs uppercase tracking-widest shadow-lg shadow-brand/20"
                >
                  {submitting ? "Registering..." : "Apply App"}
                </button>
              </form>
            </div>
          </div>
          <div className="lg:col-span-2">
            <div className="bg-white rounded-[2.5rem] border border-slate-100 shadow-sm p-8 h-full">
              <h3 className="text-xl font-bold mb-6">Tracked Application</h3>
              {sources.length > 0 ? (
                sources.map((s) => (
                  <div
                    key={s.id}
                    className="p-6 bg-slate-50 rounded-2xl border border-slate-100 flex justify-between items-center mb-4"
                  >
                    <div>
                      <p className="font-bold text-slate-900">{s.app_id}</p>
                      <p className="text-xs text-slate-400 font-bold uppercase">
                        {s.platform}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleSync(s.id)}
                        className="p-3 bg-white rounded-xl shadow-sm text-brand"
                      >
                        {syncing === s.id ? (
                          <Loader2 className="animate-spin" />
                        ) : (
                          <RefreshCw className="w-5 h-5" />
                        )}
                      </button>
                      <button
                        onClick={() => handleDeleteSource(s.id)}
                        className="p-3 bg-white rounded-xl shadow-sm text-rose-500 hover:bg-rose-50 transition-colors"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-20 text-center text-slate-300 italic font-medium">
                  No application registered.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === "webhooks" && (
        <div className="space-y-8">
          <div className="bg-slate-900 p-12 rounded-[3rem] text-white relative overflow-hidden shadow-2xl">
            <div className="relative z-10">
              <h2 className="text-4xl font-black mb-4">API Credentials</h2>
              <p className="text-slate-400 text-lg mb-10">
                Unique UUID and Secret Key for{" "}
                <strong className="text-white">
                  {fullProject?.name || activeProject?.name}
                </strong>
                .
              </p>
              <div className="bg-white/5 border border-white/10 rounded-[2rem] p-8 space-y-6">
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-widest mb-2">
                    Webhook Endpoint
                  </label>
                  <div className="flex gap-4">
                    <div className="flex-1 bg-black/40 px-6 py-4 rounded-xl font-mono text-sm text-emerald-400 border border-white/5 overflow-x-auto whitespace-nowrap">
                      {fullProject?.uuid
                        ? `${window.location.protocol}//${window.location.host}/api/collect/${fullProject.uuid}`
                        : "Generating..."}
                    </div>
                    <button
                      onClick={() =>
                        copyToClipboard(
                          fullProject?.uuid
                            ? `${window.location.protocol}//${window.location.host}/api/collect/${fullProject.uuid}`
                            : "",
                        )
                      }
                      className="p-4 bg-brand rounded-xl hover:opacity-90 transition-all"
                    >
                      <Copy className="w-5 h-5" />
                    </button>
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-500 uppercase tracking-widest mb-2">
                    Secret api_key
                  </label>
                  <div className="flex gap-4">
                    <div className="flex-1 bg-black/40 px-6 py-4 rounded-xl font-mono text-sm text-brand border border-white/5 overflow-x-auto whitespace-nowrap">
                      {showApiKey
                        ? fullProject?.api_key
                        : "••••••••••••••••••••••••••••••••"}
                    </div>
                    <button
                      onClick={() => setShowApiKey(!showApiKey)}
                      className="p-4 bg-white/5 rounded-xl hover:bg-white/10 transition-all"
                    >
                      {showApiKey ? <EyeOff /> : <Eye />}
                    </button>
                    <button
                      onClick={() =>
                        copyToClipboard(fullProject?.api_key || "")
                      }
                      className="p-4 bg-white/5 rounded-xl hover:bg-white/10 transition-all"
                    >
                      <Copy />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="bg-white p-10 rounded-[3rem] border border-slate-100 shadow-sm">
              <h3 className="text-xl font-bold mb-6">Payload Specification</h3>
              <pre className="bg-slate-50 p-6 rounded-2xl text-xs font-mono text-slate-600 overflow-x-auto whitespace-pre-wrap">
                {webhookExample}
              </pre>
            </div>
            <div className="bg-white p-10 rounded-[3rem] border border-slate-100 shadow-sm">
              <h3 className="text-xl font-bold mb-6">Webhook Simulator</h3>
              <div className="space-y-4">
                <input
                  type="text"
                  id="sim-text"
                  placeholder="Enter test comment..."
                  className="w-full px-6 py-4 bg-slate-50 border border-slate-100 rounded-2xl outline-none font-bold text-sm"
                />
                <button
                  onClick={handleTestPayload}
                  className="w-full bg-slate-900 text-white py-4 rounded-2xl font-bold uppercase text-xs tracking-widest shadow-xl shadow-slate-200"
                >
                  Send Test Payload
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === "alerts" && (
        <div className="bg-slate-900 p-10 rounded-[3rem] shadow-2xl text-white">
          <h2 className="text-2xl font-black mb-8 flex items-center gap-3">
            <Bell className="text-brand" /> Smart Alert Rules
          </h2>
          <div className="space-y-4">
            {alerts.map((a) => (
              <div
                key={a.id}
                className="p-4 bg-white/5 border border-white/10 rounded-2xl flex justify-between items-center group"
              >
                <div>
                  <p className="font-bold">{a.name}</p>
                  <p className="text-xs text-slate-400 uppercase">
                    Trigger: {">"}
                    {a.threshold}% Negative
                  </p>
                </div>
                <button
                  onClick={() => handleDeleteAlert(a.id)}
                  className="opacity-0 group-hover:opacity-100 text-rose-500 hover:bg-rose-500/10 p-2 rounded-xl transition-all"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
            {alerts.length === 0 && (
              <div className="py-20 text-center text-slate-500 italic font-medium">
                No alerts configured.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
