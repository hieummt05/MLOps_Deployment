"use client";

import { useAuth } from "@/context/AuthContext";
import * as modelManagementApi from "@/features/model-management/api";
import { apiErrorMessage } from "@/lib/api/client";
import type { DisplayRun, RegisteredModel } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

export function useRegistry() {
  const { user, loading: authLoading } = useAuth();

  const router = useRouter();

  const [models, setModels] = useState<RegisteredModel[]>([]);

  const [runs, setRuns] = useState<DisplayRun[]>([]);

  const [deploying, setDeploying] = useState<string | null>(null);

  const [submitError, setSubmitError] = useState<string | null>(null);
  const [pollError, setPollError] = useState<string | null>(null);
  const pending = useRef<AbortController | null>(null);

  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async (force = false) => {
    if (pending.current && !force) return;
    pending.current?.abort();
    const request = new AbortController();
    pending.current = request;
    try {
      const config = { signal: request.signal, timeout: 10000 };
      const [modelsRes, githubRunsRes] = await Promise.allSettled([
        modelManagementApi.listModels(config),
        modelManagementApi.listGithubRuns(config),
      ]);
      if (request.signal.aborted) return;
      if (modelsRes.status === "fulfilled") setModels(modelsRes.value.data || []);
      if (githubRunsRes.status === "rejected") throw githubRunsRes.reason;

      const deployWorkflows = [
        "basic_release.yml",
        "ci.yml",
        "manual_build_deploy_model_service.yml",
        "manual_deploy_model.yml",
      ];
      const githubRuns = (githubRunsRes.value.data || [])
        .filter((r) => deployWorkflows.includes(r.path?.split("/").pop() || ""))
        .map((r) => ({
          id: r.id,
          type: "GitHub (Build/Deploy)",
          status: r.conclusion || r.status,
          time: r.created_at,
          details: r.display_title || r.name,
          raw: r,
        }));

      setRuns(
        githubRuns.sort(
          (a, b) => new Date(b.time).getTime() - new Date(a.time).getTime(),
        ),
      );
      if (modelsRes.status === "rejected") throw modelsRes.reason;
      setPollError(null);
    } catch (err) {
      if (!request.signal.aborted)
        setPollError("Release data may be outdated. " + apiErrorMessage(err, "Registry unavailable"));
    } finally {
      if (pending.current === request) {
        pending.current = null;
        setLoading(false);
      }
    }
  }, []);

  const active = runs.some(r=>["queued","building","published","deploying","verifying","recovering","halted"].includes(r.status));
  const fastPolling = active || !!pollError;
  useEffect(() => {
    const allowedRoles = ["admin", "ai_engineer", "analyst"];
    if (!authLoading && !allowedRoles.includes(user?.role || ""))
      router.push("/");
    if (allowedRoles.includes(user?.role || "")) {
      fetchData();
      const interval = setInterval(() => fetchData(), fastPolling ? 2000 : 15000);
      return () => {
        clearInterval(interval);
        pending.current?.abort();
        pending.current = null;
      };
    }
  }, [user, authLoading, fetchData, router, fastPolling]);

  const handleDeploy = async (version: string, modelName: string) => {
    if (!window.confirm(`Change the shared ${modelName} demo to v${version}? This affects all workspaces.`)) return;
    setDeploying(version);
    setSubmitError(null);
    try {
      const token = localStorage.getItem("token");
      const { data } = await modelManagementApi.promoteModel(null, {
        params: { version, model_name: modelName },
        headers: { Authorization: `Bearer ${token}` },
      });

      // Show the accepted request immediately, even before the history poll returns.
      if (data.status === "queued") {
        const time = new Date(data.time ?? Date.now()).toISOString();
        const name = `${modelName} → v${version}`;
        const raw = { id: data.id ?? time, name, path: "basic_release.yml", status: "queued", created_at: time, html_url: "" };
        setRuns(old => [{ id: raw.id, type: "GitHub (Build/Deploy)", status: raw.status, time, details: name, raw }, ...old]);
      }
      await fetchData(true);
    } catch (err) {
      setSubmitError(apiErrorMessage(err, "Error deploying model"));
      void fetchData(true);
    } finally {
      setDeploying(null);
    }
  };
  return {
    active: active || !!pollError,
    user,
    authLoading,
    router,
    models,
    setModels,
    runs,
    setRuns,
    deploying,
    setDeploying,
    pollError,
    submitError,
    setSubmitError,
    loading,
    setLoading,
    fetchData,
    handleDeploy,
  };
}
