"use client";

import { VersionActivityCharts } from "@/features/analytics/components/VersionActivityCharts";
import { RatingCharts } from "@/features/analytics/components/RatingCharts";
import { TrendSummary } from "@/features/analytics/components/TrendSummary";
import { KeywordBreakdown } from "@/features/analytics/components/KeywordBreakdown";
import { PrintReportHeader } from "@/features/reports/components/PrintReportHeader";
import { WorkspaceAuditPanel } from "@/features/reviews/components/WorkspaceAuditPanel";
import { DeleteWorkspaceButton } from "@/features/workspaces/components/DeleteWorkspaceButton";
import { MonitoringToolbar } from "@/features/workspaces/components/MonitoringToolbar";
import type { HubController } from "../hooks/useHubController";
export function WorkspaceHubView(
  props: Pick<
    HubController,
    | "source" | "stats" | "loadedProject"
    | "saveWorkspaceModel"
    | "activeProject"
    | "savingWsModel"
    | "exportSentiment"
    | "setExportSentiment"
    | "exportLimit"
    | "setExportLimit"
    | "handleExport"
    | "exportingReport"
    | "handleBackendReport"
    | "name"
    | "monthlyData"
    | "sentimentData"
    | "ratingDist"
    | "topPositiveIssues"
    | "topIssues"
    | "versionData"
    | "versionNegativeData"
    | "days"
    | "heatmapData"
    | "handleSaveConfig"
    | "savingConfig"
    | "slackUrl"
    | "setSlackUrl"
    | "alertTemplates"
    | "setNewRule"
    | "newRule"
    | "handleAddRule"
    | "alertRules"
    | "handleDeleteRule"
    | "supportEmail"
    | "setSupportEmail"
    | "handleForwardTickets"
    | "forwarding"
    | "tickets"
    | "handleTestRule"
    | "pendingCorrections"
    | "submitChanges"
    | "submittingChanges"
    | "fullHistory"
    | "handleCorrection"
    | "handleDeleteProject"
  >,
) {
  return (
    <div className="animate-in slide-in-from-bottom duration-700 space-y-16">
      <MonitoringToolbar {...props} />
      <PrintReportHeader {...props} />
      {props.loadedProject!==props.activeProject?.id ? <p>Loading current source…</p> : <>
      <details className="rounded-3xl border p-6 bg-white text-slate-600">
        <summary className="font-bold cursor-pointer text-slate-900">Data Source &amp; Processing · {props.source?.platform || props.source?.strategy || "Not configured"}</summary>
        <dl className="grid gap-4 mt-5 md:grid-cols-3 text-sm">
          <div><dt>Application ID</dt><dd>{props.source?.app_id || "—"}</dd></div>
          <div><dt>Last sync</dt><dd>{props.source?.last_sync ? new Date(props.source.last_sync).toLocaleString() : "—"}</dd></div>
          <div><dt>Current reviews</dt><dd>{props.stats?.total_predictions ?? 0}</dd></div>
        </dl>
        <p className="mt-4">{props.source?.strategy==="crawler" ? "US storefront · "+(props.source.platform==="Google Play"?"Newest & most relevant reviews":"Recent public App Store reviews")+" · Up to 500 per sync, deduplicated within this source." : "Reviews are submitted by your application via webhook."}</p>
        <p>Source → Workspace model → One of eight emotions → MongoDB (predictions_log) → Analytics</p>
        <p className="mt-3">Trends count emotions by review month, not sync time. Split shows their proportions. Ratings show averages and 1–5 star counts. Versions refer to the reviewed app.</p>
      </details>
      {!props.sentimentData.length ? <div className="bg-white rounded-3xl text-center p-12"><h2 className="text-xl font-bold">No monitoring data yet</h2><p>{props.source?.strategy==="crawler"?"Open Automation Hub and sync your application.":"Send a review through the workspace webhook."}</p></div> : <>
      <TrendSummary {...props} />
      <RatingCharts {...props} />
      <KeywordBreakdown {...props} />
      <VersionActivityCharts {...props} />

      <WorkspaceAuditPanel {...props} fullHistory={props.fullHistory.filter((r)=>r.source_epoch===props.source?.epoch)}/>
      </>}
      </>}
      <DeleteWorkspaceButton {...props} />
    </div>
  );
}
