"use client";
import { useEffect } from "react";
import { useAlertsActions } from "@/features/alerts/hooks/useAlertsActions";
import { useAnalysisActions } from "@/features/analysis/hooks/useAnalysisActions";
import { useHubMetrics } from "@/features/analytics/hooks/useHubMetrics";
import { useConnectorsActions } from "@/features/connectors/hooks/useConnectorsActions";
import { useReportsActions } from "@/features/reports/hooks/useReportsActions";
import { useReviewsActions } from "@/features/reviews/hooks/useReviewsActions";
import { useWorkspacesActions } from "@/features/workspaces/hooks/useWorkspacesActions";
import { useHubData } from "./useHubData";
import { useHubState } from "./useHubState";

/** Compose feature hooks while preserving the existing refresh sequence. */
export function useHubController() {
  const state = useHubState();
  const data = useHubData(state);
  const {setPendingCorrections, setShowAuditModal, setAuditBatchName} = state;
  useEffect(() => {
    setPendingCorrections({});
    setShowAuditModal(false);
    setAuditBatchName("");
  }, [state.activeProject?.id, data.source?.epoch, setPendingCorrections, setShowAuditModal, setAuditBatchName]);
  const context = { ...state, ...data };
  const metrics = useHubMetrics(state);
  const analysis = useAnalysisActions(context);
  const workspaces = useWorkspacesActions(context);
  const alerts = useAlertsActions(context);
  const reviews = useReviewsActions(context, data.source?.epoch);
  const reports = useReportsActions(context);
  const connectors = useConnectorsActions(context);
  return {
    ...state,
    ...data,
    ...metrics,
    ...analysis,
    ...workspaces,
    ...alerts,
    ...reviews,
    ...reports,
    ...connectors,
  };
}
export type HubController = ReturnType<typeof useHubController>;
