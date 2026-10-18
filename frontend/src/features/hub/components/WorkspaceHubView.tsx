"use client";

import { WorkspaceAlertsPanel } from "@/features/alerts/components/WorkspaceAlertsPanel";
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
      <TrendSummary {...props} />
      <RatingCharts {...props} />
      <KeywordBreakdown {...props} />
      <VersionActivityCharts {...props} />
      <WorkspaceAlertsPanel {...props} />
      <WorkspaceAuditPanel {...props} />
      <DeleteWorkspaceButton {...props} />
    </div>
  );
}
