"use client";
import * as alertsApi from "@/features/alerts/api";
import * as analyticsApi from "@/features/analytics/api";
import * as modelManagementApi from "@/features/model-management/api";
import * as reviewsApi from "@/features/reviews/api";
import * as workspacesApi from "@/features/workspaces/api";
import { useCallback, useEffect } from "react";
import type { HubState } from "./useHubState";
export function useHubData({
  activeProject,
  user,
  setStats,
  setMonthlyData,
  setProjects,
  setFullHistory,
  setAuditLogs,
  setModelOptions,
  setGlobalModel,
  setApplyMode,
  setAlertRules,
  setTickets,
  setSlackUrl,
  setSupportEmail,
  setTopIssues,
  setTopPositiveIssues,
  setVersionData,
  setVersionNegativeData,
  setHeatmapData,
  setRatingDist,
  setLoading,
  authLoading,
  router,
}: Pick<
  HubState,
  | "activeProject"
  | "user"
  | "setStats"
  | "setMonthlyData"
  | "setProjects"
  | "setFullHistory"
  | "setAuditLogs"
  | "setModelOptions"
  | "setGlobalModel"
  | "setApplyMode"
  | "setAlertRules"
  | "setTickets"
  | "setSlackUrl"
  | "setSupportEmail"
  | "setTopIssues"
  | "setTopPositiveIssues"
  | "setVersionData"
  | "setVersionNegativeData"
  | "setHeatmapData"
  | "setRatingDist"
  | "setLoading"
  | "authLoading"
  | "router"
>) {
  const fetchData = useCallback(async () => {
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };
      const params = { project_id: activeProject?.id || null };

      const [
        statsRes,
        analyticsRes,
        projectsRes,
        historyRes,
        auditRes,
        modelsRes,
        configRes,
      ] = await Promise.all([
        analyticsApi.getStats({ headers, params }),
        analyticsApi.getMonthlyAnalytics({ headers, params }),
        workspacesApi.listProjects({ headers }),
        reviewsApi.getHistory({ headers, params }),
        user?.role === "admin"
          ? reviewsApi.getAuditLogs({ headers })
          : Promise.resolve({ data: [] }),
        modelManagementApi.listModels({ headers }).catch(() => ({ data: [] })),
        user?.role === "admin"
          ? workspacesApi.getSystemConfig({ headers }).catch(() => ({
              data: { current_model_key: "basic", apply_mode: "manual" },
            }))
          : Promise.resolve({
              data: { current_model_key: "basic", apply_mode: "manual" },
            }),
      ]);

      setStats(statsRes.data);
      setMonthlyData(analyticsRes.data || []);
      setProjects(projectsRes.data || []);
      setFullHistory(historyRes.data || []);
      setAuditLogs(auditRes.data || []);
      setModelOptions(modelsRes.data || []);
      if (configRes.data?.current_model_key)
        setGlobalModel(configRes.data.current_model_key);
      if (
        configRes.data?.apply_mode === "manual" ||
        configRes.data?.apply_mode === "auto"
      )
        setApplyMode(configRes.data.apply_mode);

      if (activeProject) {
        const [
          alertsRes,
          ticketsRes,
          detailsRes,
          issuesRes,
          posIssuesRes,
          versionRes,
          versionNegRes,
          heatmapRes,
          ratingRes,
        ] = await Promise.all([
          alertsApi.listAlerts({ headers, params }),
          alertsApi.listTickets({ headers, params }),
          workspacesApi.getApiProjectsById(activeProject.id, { headers }),
          analyticsApi.getApiAnalyticsTopIssues({ headers, params }),
          analyticsApi.getApiAnalyticsTopPositiveIssues({ headers, params }),
          analyticsApi.getApiAnalyticsVersionSentiment({ headers, params }),
          analyticsApi.getApiAnalyticsVersionNegativeSentiment({
            headers,
            params,
          }),
          analyticsApi.getApiAnalyticsHeatmap({ headers, params }),
          analyticsApi.getApiAnalyticsRatingDistribution({ headers, params }),
        ]);
        setAlertRules(alertsRes.data || []);
        setTickets(ticketsRes.data || []);
        setSlackUrl(detailsRes.data.slack_webhook || "");
        setSupportEmail(detailsRes.data.support_email || "");
        setTopIssues(issuesRes.data || []);
        setTopPositiveIssues(posIssuesRes.data || []);
        setVersionData(versionRes.data || []);
        setVersionNegativeData(versionNegRes.data || []);
        setHeatmapData(heatmapRes.data || []);
        setRatingDist(ratingRes.data || []);
      }
    } catch (err) {
      console.error("Fetch failed", err);
    } finally {
      setLoading(false);
    }
  }, [
    activeProject,
    user,
    setStats,
    setMonthlyData,
    setProjects,
    setFullHistory,
    setAuditLogs,
    setModelOptions,
    setGlobalModel,
    setApplyMode,
    setAlertRules,
    setTickets,
    setSlackUrl,
    setSupportEmail,
    setTopIssues,
    setTopPositiveIssues,
    setVersionData,
    setVersionNegativeData,
    setHeatmapData,
    setRatingDist,
    setLoading,
  ]);

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      router.push("/login");
      return;
    }
    fetchData();
  }, [user, authLoading, activeProject, fetchData, router]);
  return { fetchData };
}
