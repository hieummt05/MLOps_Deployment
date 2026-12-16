"use client";

import { useAuth } from "@/context/AuthContext";
import * as modelManagementApi from "@/features/model-management/api";
import { apiErrorMessage } from "@/lib/api/client";
import type { DisplayRun, RegisteredModel } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

export function useRegistry() {
  const { user, loading: authLoading } = useAuth();

  const router = useRouter();

  const [models, setModels] = useState<RegisteredModel[]>([]);

  const [runs, setRuns] = useState<DisplayRun[]>([]);

  const [deploying, setDeploying] = useState<string | null>(null);

  const [status, setStatus] = useState<{
    type: "success" | "error";
    msg: string;
  } | null>(null);

  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };
      const [modelsRes, githubRunsRes] = await Promise.all([
        modelManagementApi.listModels({ headers }),
        modelManagementApi.listGithubRuns({ headers }),
      ]);

      setModels(modelsRes.data || []);

      const deployWorkflows = [
        "basic_release.yml",
        "ci.yml",
        "manual_build_deploy_model_service.yml",
        "manual_deploy_model.yml",
      ];
      const githubRuns = (githubRunsRes.data || [])
        .filter((r) => deployWorkflows.includes(r.path?.split("/").pop() || ""))
        .map((r) => ({
          id: r.id,
          type: "GitHub (Build/Deploy)",
          status: r.conclusion || r.status,
          time: r.created_at,
          details: r.display_title || r.name,
          raw: r,
        }));

      setStatus(old=>old?.type==="success"&&!githubRuns.some(r=>r.status==="queued")?null:old);
      setRuns(
        githubRuns.sort(
          (a, b) => new Date(b.time).getTime() - new Date(a.time).getTime(),
        ),
      );
    } catch (err) {
      setStatus({type:"error", msg: apiErrorMessage(err, "Registry unavailable")});
    } finally {
      setLoading(false);
    }
  }, []);

  const active = runs.some(r=>["queued","building","published","deploying","verifying","recovering","halted"].includes(r.status));
  useEffect(() => {
    const allowedRoles = ["admin", "ai_engineer", "analyst"];
    if (!authLoading && !allowedRoles.includes(user?.role || ""))
      router.push("/");
    if (allowedRoles.includes(user?.role || "")) {
      fetchData();
      const interval = setInterval(fetchData, active ? 2000 : 15000);
      return () => clearInterval(interval);
    }
  }, [user, authLoading, fetchData, router, active]);

  const handleDeploy = async (version: string, modelName: string) => {
    if (!window.confirm(`Change the shared ${modelName} demo to v${version}? This affects all workspaces.`)) return;
    setDeploying(version);
    setStatus(null);
    try {
      const token = localStorage.getItem("token");
      await modelManagementApi.promoteModel(null, {
        params: { version, model_name: modelName },
        headers: { Authorization: `Bearer ${token}` },
      });

      setStatus({
        type: "success",
        msg: `${modelName} v${version} queued for GitOps. Verify the served version after rollout.`,
      });
      fetchData();
    } catch (err) {
      setStatus({
        type: "error",
        msg: apiErrorMessage(err, "Error deploying model"),
      });
    } finally {
      setDeploying(null);
    }
  };
  return {
    active,
    user,
    authLoading,
    router,
    models,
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
  };
}
