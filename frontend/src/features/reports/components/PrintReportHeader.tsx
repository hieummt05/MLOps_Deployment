"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
export function PrintReportHeader({
  activeProject,
  name,
}: Pick<HubController, "activeProject" | "name">) {
  return (
    <div className="hidden print:block mb-10 border-b-2 border-slate-100 pb-8 text-center">
      <h1 className="text-3xl font-black text-slate-900 uppercase tracking-tighter mb-2">
        Spotify Sentiment Analysis Report
      </h1>
      <p className="text-slate-500 font-bold uppercase tracking-widest text-xs">
        Generated on {new Date().toLocaleDateString("vi-VN")} • Project:{" "}
        {activeProject?.name || "Platform-Wide"}
      </p>
    </div>
  );
}
