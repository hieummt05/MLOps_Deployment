"use client";

import { serviceLinks } from "@/lib/serviceLinks";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import * as modelManagementApi from "@/features/model-management/api";
import * as workspacesApi from "@/features/workspaces/api";
import { apiErrorMessage } from "@/lib/api/client";
import type { Dataset, DisplayRun, Project, UploadPreview } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

export function useTraining() {
  const { user, loading: authLoading } = useAuth();

  const { activeProject, setActiveProject } = useProject();

  const router = useRouter();

  const [datasets, setDatasets] = useState<Dataset[]>([]);

  const [projects, setProjects] = useState<Project[]>([]);

  const [runs, setRuns] = useState<DisplayRun[]>([]);

  const [selectedDataset, setSelectedDataset] = useState<string>("");

  const [selectedTier, setSelectedTier] = useState<string>("basic");

  const [preview, setPreview] = useState<UploadPreview | null>(null);
  const uploading = selectedDataset === "upload";
  useEffect(() => {
    setPreview(null);
    setStatus(null);
  }, [activeProject?.id, selectedTier, selectedDataset]);

  const [triggering, setTriggering] = useState(false);

  const [status, setStatus] = useState<{
    type: "success" | "error";
    msg: string;
  } | null>(null);

  const [loading, setLoading] = useState(true);

  const [viewingLogs, setViewingLogs] = useState<string | null>(null);

  const [logs, setLogs] = useState<string>("");

  const [fetchingLogs, setFetchingLogs] = useState(false);

  const fetchData = useCallback(async () => {
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };
      const params = { project_id: activeProject?.id || null };

      const [datasetsRes, airflowRunsRes, githubRunsRes, projectsRes] =
        await Promise.all([
          modelManagementApi.listDatasets({ headers, params }),
          modelManagementApi.listAirflowRuns({ headers }),
          modelManagementApi.listGithubRuns({ headers }),
          workspacesApi.listProjects({ headers }),
        ]);

      setDatasets(datasetsRes.data);
      setProjects(projectsRes.data || []);

      const airflowRuns = (airflowRunsRes.data || []).map((r) => ({
        id: r.dag_run_id,
        type: "Airflow (Training)",
        status: r.state,
        time: r.execution_date,
        details: r.conf?.data_source
          ? `${r.conf.tier?.toUpperCase() || "Basic"} · 50K + ${r.conf.upload ? r.conf.upload.accepted + " CSV · " + r.conf.upload.file_sha.slice(0,12) : "100 synthetic"} · ${r.dag_run_id} ${r.conf.finished ? " · ended "+new Date(r.conf.finished).toLocaleString() : ""}`
          : "Spotify Sentiment Pipeline",
        raw: r,
      }));

      const githubRuns = (githubRunsRes.data || [])
        .filter((r) => /manual_train(_v2)?\.yml$/.test(r.path || ""))
        .map((r) => ({
          id: r.id,
          type: "GitHub (Training)",
          status: r.conclusion || r.status,
          time: r.created_at,
          details: r.display_title || r.name,
          raw: r,
        }));

      const combinedRuns = [...airflowRuns, ...githubRuns].sort(
        (a, b) => new Date(b.time).getTime() - new Date(a.time).getTime(),
      );

      setRuns(combinedRuns);

      if (!selectedDataset && datasetsRes.data.length > 0) {
        setSelectedDataset(prev => prev || datasetsRes.data[0].source);
      }
    } catch (err) {
      setStatus({type:"error", msg:apiErrorMessage(err,"Training service unavailable")});
    } finally {
      setLoading(false);
    }
  }, [activeProject, selectedDataset]);

  useEffect(() => {
    const allowedRoles = ["admin", "ai_engineer", "analyst"];
    if (!authLoading && !allowedRoles.includes(user?.role || ""))
      router.push("/");
    if (allowedRoles.includes(user?.role || "")) {
      fetchData();
      const interval = setInterval(fetchData, 15000);
      return () => clearInterval(interval);
    }
  }, [user, authLoading, fetchData, router]);

  const handleTrain = async () => {
    const projectId = activeProject?.id;
    if (!projectId)
      return alert("Please select a workspace first from the Dashboard.");

    setTriggering(true);
    setStatus(null);
    try {
      const token = localStorage.getItem("token");
      const source = uploading ? preview?.source : selectedDataset;
      if (!source) throw new Error("Validate the CSV before training.");
      const queued = await modelManagementApi.triggerTraining(null, {
        params: {
          dataset_source: source,
          project_id: projectId,
          tier: selectedTier,
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      setPreview(null);
      setStatus({
        type: "success",
        msg: `Airflow queued: ${queued.data.message}`,
      });
      await fetchData();
    } catch (err) {
      setStatus({
        type: "error",
        msg: apiErrorMessage(err, "Failed to trigger pipeline"),
      });
    } finally {
      setTriggering(false);
    }
  };

  const handleFetchLogs = async (run: DisplayRun) => {
    if (run.type.includes("Airflow")) {
      window.open(`${serviceLinks.airflow}dags/retrain_basic/runs/${encodeURIComponent(run.id)}`, "_blank", "noopener,noreferrer");
    } else {
      window.open(run.raw.html_url, "_blank");
    }
  };
  return {
    user,
    authLoading,
    activeProject,
    setActiveProject,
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
  };
}
