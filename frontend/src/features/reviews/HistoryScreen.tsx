"use client";
import { EMOTIONS, emotionName, emotionStyle } from "@/types/domain";
import { clsx } from "clsx";
import {
  Calendar,
  Download,
  Loader2,
  MessageSquare,
} from "lucide-react";

import { Pagination } from "./components/Pagination";
import { useHistory } from "./hooks/useHistory";
import type { Review } from "@/types/domain";

function classification(item: Review) {
  return {
    sentiment: item.sentiment_corrected ?? item.sentiment,
    emotion: item.emotion_corrected ?? item.emotion,
  };
}

export default function HistoryScreen() {
  const {
    rows, pagination, source, setSource,
    loading,
    exportLimit,
    setExportLimit,
    exportSentiment,
    setExportSentiment,
    handleDownloadLogs,
  } = useHistory();
  if (loading)
    return (
      <div className="flex flex-col items-center justify-center h-[60vh]">
        <Loader2 className="w-12 h-12 text-brand animate-spin mb-4" />
        <p className="text-gray-500 font-medium italic">
          Retrieving neural footprints...
        </p>
      </div>
    );
  return (
    <div className="max-w-7xl mx-auto py-10 px-4 animate-in fade-in duration-500">
      <div className="mb-10 flex flex-wrap justify-between items-end gap-5">
        <div>
          <h1 className="text-4xl font-black text-slate-900 mb-2 tracking-tight">
            Intelligence Logs
          </h1>
          <p className="text-slate-500 font-medium">
            Sentiment and emotion for each review.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 bg-white p-2 rounded-[1.5rem] border border-slate-100 shadow-sm">
          <select
            aria-label="Filter logs and CSV"
            value={exportSentiment}
            onChange={(e) => setExportSentiment(e.target.value)}
            className="bg-slate-50 text-xs font-bold uppercase px-3 py-2 rounded-xl outline-none"
          >
            <option value="all">All classifications</option>
            <optgroup label="Sentiment">
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </optgroup>
            <optgroup label="Emotion">
              {EMOTIONS.map(label => <option key={label} value={label}>{emotionName(label)}</option>)}
            </optgroup>
          </select>
          <select aria-label="Source" value={source} onChange={e => setSource(e.target.value)}
            className="bg-slate-50 text-xs font-bold px-3 py-2 rounded-xl">
            <option value="all">All sources</option>
            <option value="instant_analysis">Instant</option>
            <option value="csv_upload">Bulk</option>
            <option value="Bulk Analysis">Bulk (legacy)</option>
            <option value="crawler">Crawler</option>
            <option value="webhook_async">Webhook</option>
          </select>
          <select
            value={exportLimit}
            onChange={(e) => setExportLimit(parseInt(e.target.value))}
            className="bg-slate-50 text-xs font-bold uppercase px-3 py-2 rounded-xl outline-none"
          >
            <option value={0}>Download All</option>
            <option value={100}>Last 100</option>
            <option value={500}>Last 500</option>
            <option value={1000}>Last 1000</option>
          </select>
          <button
            onClick={handleDownloadLogs}
            className="bg-slate-900 text-white px-6 py-2 rounded-xl text-xs font-bold uppercase tracking-widest flex items-center gap-2 hover:bg-slate-800 transition-all shadow-lg shadow-slate-200"
          >
            <Download className="w-4 h-4" /> Download Logs CSV
          </button>
        </div>
      </div>

      <Pagination {...pagination} />
      <div className="bg-white rounded-[2.5rem] shadow-xl shadow-slate-200/40 border border-slate-100 overflow-hidden">
        <div className="max-h-[70vh] overflow-auto custom-scrollbar">
          <table className="w-full min-w-[920px] text-left">
            <thead className="sticky top-0 bg-slate-50/90 backdrop-blur-md z-10 border-b border-slate-100">
              <tr className="text-slate-400 text-xs font-bold uppercase tracking-[0.2em]">
                <th className="px-5 py-5">Intelligence Snippet</th>
                <th className="px-5 py-5">AI Classification</th>
                <th className="px-5 py-5">Emotion</th>
                <th className="px-5 py-5">Version</th>
                <th className="px-5 py-5">Timestamp</th>
                <th className="px-5 py-5 text-right">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {rows.map(item => {
                const { sentiment, emotion } = classification(item);
                return (
                  <tr
                    key={item.id}
                    className="hover:bg-slate-50/50 transition-colors group"
                  >
                    <td className="px-5 py-5">
                      <div className="flex items-center gap-4">
                        <div className="w-10 h-10 bg-slate-50 rounded-xl flex items-center justify-center text-slate-300 group-hover:bg-white transition-colors">
                          <MessageSquare className="w-5 h-5" />
                        </div>
                        <p title={item.text} className="text-sm font-bold text-slate-900 line-clamp-1 max-w-[330px]">
                          {item.text}
                        </p>
                      </div>
                    </td>
                    <td className="px-5 py-5">
                      <span className={clsx("inline-block rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide",
                        sentiment === "positive" ? "bg-emerald-50 text-emerald-700" :
                        sentiment === "negative" ? "bg-rose-50 text-rose-700" : "bg-blue-50 text-blue-700"
                      )}>
                        {sentiment ?? "—"}
                      </span>
                    </td>
                    <td className="px-5 py-5">
                      {emotion ? (
                        <span className={clsx("inline-block rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide whitespace-nowrap", emotionStyle[emotion])}>
                          {emotionName(emotion)}
                        </span>
                      ) : <span title="No single emotion recorded" className="text-slate-400">—</span>}
                    </td>
                    <td className="px-5 py-5 text-xs">{item.model_version ?? "—"}</td>
                    <td className="px-5 py-5">
                      <div className="flex items-center gap-2 text-xs font-bold text-slate-400">
                        <Calendar className="w-4 h-4" />
                        {new Date(
                          item.timestamp || Date.now(),
                        ).toLocaleString()}
                      </div>
                    </td>
                    <td className="px-5 py-5 text-right font-black text-slate-900 text-sm">
                      {typeof item.confidence === "number"
                        ? `${(item.confidence * 100).toFixed(1)}%`
                        : "N/A"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
