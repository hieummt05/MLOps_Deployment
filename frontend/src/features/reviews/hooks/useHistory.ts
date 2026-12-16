"use client";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import * as reportsApi from "@/features/reports/api";
import { useLogPage } from "./useLogPage";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

export function useHistory() {
  const { user, loading: authLoading } = useAuth();

  const { activeProject } = useProject();

  const router = useRouter();

  const [exportLimit, setExportLimit] = useState<number>(0);

  const [exportSentiment, setExportSentiment] = useState<string>("all");

  const [source, setSource] = useState("all");
  const logs = useLogPage(user ? activeProject?.id ?? 0 : undefined,
    "history", exportSentiment, source);

  useEffect(() => {
    if (!authLoading && !user) router.push("/login");
  }, [user, authLoading, router]);

  const handleDownloadLogs = async () => {
    try {
      const token = localStorage.getItem("token");
      const url = activeProject
        ? `/api/export/excel/${activeProject.id}`
        : `/api/export/global/excel`;

      const res = await reportsApi.downloadCsv(url, {
        params: { ...logs.filters, limit: exportLimit },
        headers: { Authorization: `Bearer ${token}` },
        responseType: "blob",
      });

      const downloadUrl = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = downloadUrl;
      const filename = activeProject
        ? `logs_project_${activeProject.name}.csv`
        : `global_intelligence_logs.csv`;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      alert("Download failed. Please ensure you are logged in.");
    }
  };
  return {
    user,
    authLoading,
    activeProject,
    router,
    ...logs, source, setSource,
    exportLimit,
    setExportLimit,
    exportSentiment,
    setExportSentiment,
    handleDownloadLogs,
  };
}
