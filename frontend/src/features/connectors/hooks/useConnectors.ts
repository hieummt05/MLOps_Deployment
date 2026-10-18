"use client";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import * as alertsApi from "@/features/alerts/api";
import * as connectorsApi from "@/features/connectors/api";
import * as workspacesApi from "@/features/workspaces/api";
import type { AlertRule, Connector, Project } from "@/types/domain";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

export function useConnectors() {
  const { user, loading: authLoading } = useAuth();

  const { activeProject, setActiveProject } = useProject();

  const router = useRouter();

  const searchParams = useSearchParams();

  const [activeTab, setActiveTab] = useState<
    "crawlers" | "webhooks" | "alerts"
  >("crawlers");

  const [loading, setLoading] = useState(true);

  const [submitting, setSubmitting] = useState(false);

  const [status, setStats] = useState<{
    type: "success" | "error";
    msg: string;
  } | null>(null);

  const [syncing, setSyncing] = useState<number | null>(null);

  const [showApiKey, setShowApiKey] = useState(false);

  const [sources, setSources] = useState<Connector[]>([]);

  const [newAppId, setNewAppId] = useState("");

  const [newPlatform, setNewPlatform] = useState("Google Play");

  const [alerts, setAlerts] = useState<AlertRule[]>([]);

  const [fullProject, setFullProject] = useState<Project | null>(null);

  const currentMode = fullProject?.monitor_strategy?.toUpperCase() || "NONE";

  const webhookUrl = fullProject?.uuid
    ? `${window.location.protocol}//${window.location.host}/api/collect/${fullProject.uuid}`
    : "Loading...";

  const webhookExample = JSON.stringify(
    {
      api_key: fullProject?.api_key || "YOUR_API_KEY",
      text: "Sản phẩm tuyệt vời, giao hàng nhanh!",
      user_id: "customer_123",
      timestamp: new Date().toISOString(),
      rating: 5,
      app_version: "2.1.0",
    },
    null,
    2,
  );

  const copyToClipboard = (text: string) => {
    if (!text || text.includes("•") || text.includes("Loading")) return;
    navigator.clipboard.writeText(text);
    setStats({ type: "success", msg: "Copied to clipboard!" });
    setTimeout(() => setStats(null), 3000);
  };

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };

      const queryId = searchParams.get("id");
      const pid = activeProject?.id || (queryId ? parseInt(queryId) : null);

      if (!pid) {
        setLoading(false);
        return;
      }

      const params = { project_id: pid };

      const [sourcesRes, alertsRes, projectRes] = await Promise.all([
        connectorsApi.getApiConnectors({ headers, params }),
        alertsApi.listAlerts({ headers, params }),
        workspacesApi.getApiProjectsById(pid, { headers }),
      ]);

      setSources(sourcesRes.data || []);
      setAlerts(alertsRes.data || []);
      if (projectRes.data) {
        setFullProject(projectRes.data);
        // Sync context
        if (!activeProject || activeProject!.id !== projectRes.data.id) {
          setActiveProject(projectRes.data);
        }
        // Set initial tab based on strategy
        if (projectRes.data.monitor_strategy === "webhook")
          setActiveTab("webhooks");
        else setActiveTab("crawlers");
      }
    } catch (err) {
      console.error("Failed to fetch settings", err);
    } finally {
      setLoading(false);
    }
  }, [activeProject, searchParams, setActiveProject]);

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      router.push("/login");
      return;
    }
    fetchData();
  }, [user, authLoading, fetchData, router]);

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    setSubmitting(true);
    try {
      const token = localStorage.getItem("token");
      await connectorsApi.postApiConnectors(null, {
        params: {
          platform: newPlatform,
          app_id: newAppId,
          project_id: activeProject!.id,
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      setNewAppId("");
      setStats({ type: "success", msg: "Application registered!" });
      fetchData();
    } catch (err) {
      setStats({ type: "error", msg: "Failed to update" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleChangeMode = async () => {
    if (
      !confirm(
        "Are you sure you want to change monitoring strategy? This will delete current connector configurations and reset your tracking mode.",
      )
    )
      return;

    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const headers = { Authorization: `Bearer ${token}` };

      // Backend call to reset strategy and delete connectors
      await workspacesApi.postApiProjectsByIdResetStrategy(
        activeProject!.id,
        null,
        { headers },
      );

      setSources([]);
      setStats({ type: "success", msg: "Monitoring strategy reset." });
      fetchData();
    } catch (err) {
      alert("Failed to reset strategy");
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async (connectorId: number) => {
    setSyncing(connectorId);
    try {
      const token = localStorage.getItem("token");
      const res = await connectorsApi.postApiConnectorsSyncById(
        connectorId,
        null,
        { headers: { Authorization: `Bearer ${token}` } },
      );
      setStats({
        type: "success",
        msg: `Synced ${res.data.synced_count} records!`,
      });
      fetchData();
    } catch (err) {
      setStats({ type: "error", msg: "Sync failed" });
    } finally {
      setSyncing(null);
    }
  };
  const setStrategy = async (strategy: "crawler" | "webhook") => {
    try {
      const token = localStorage.getItem("token");
      await workspacesApi.putApiProjectsByIdConfig(activeProject!.id, null, {
        params: { monitor_strategy: strategy },
        headers: { Authorization: `Bearer ${token}` },
      });
      if (strategy === "webhook") {
        // Initialize default webhook source if needed (backend does this in create but if resetting it might need it)
        // Actually backend reset deletes all.
      }
      fetchData();
    } catch (err) {
      alert("Failed to set strategy");
    }
  };

  const handleDeleteSource = async (sourceId: number) => {
    const token = localStorage.getItem("token");
    await connectorsApi.deleteApiConnectorsById(sourceId, {
      headers: { Authorization: `Bearer ${token}` },
    });
    fetchData();
  };

  const handleTestPayload = async () => {
    const txt = (document.getElementById("sim-text") as HTMLInputElement).value;
    if (!txt) return alert("Enter text");
    if (!fullProject?.uuid) return alert("Credentials not ready.");
    try {
      const token = localStorage.getItem("token");
      await connectorsApi.postApiCollectById(
        fullProject.uuid,
        {
          api_key: fullProject.api_key,
          text: txt,
          timestamp: new Date().toISOString(),
          rating: 5,
          app_version: "1.0.0-test",
        },
        { headers: { Authorization: `Bearer ${token}` } },
      );
      alert("Data sent! This project will now have activity.");
      (document.getElementById("sim-text") as HTMLInputElement).value = "";
    } catch (err) {
      alert("Test failed.");
    }
  };

  const handleDeleteAlert = async (alertId: number) => {
    const token = localStorage.getItem("token");
    await alertsApi.deleteApiAlertsById(alertId, {
      headers: { Authorization: `Bearer ${token}` },
    });
    fetchData();
  };
  return {
    setStrategy,
    handleDeleteSource,
    handleTestPayload,
    handleDeleteAlert,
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
  };
}
