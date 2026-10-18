"use client";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import * as reportsApi from "@/features/reports/api";
import * as reviewsApi from "@/features/reviews/api";
import type { Review } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

export function useHistory() {
  const { user, loading: authLoading } = useAuth();

  const { activeProject } = useProject();

  const router = useRouter();

  const [history, setHistory] = useState<Review[]>([]);

  const [loading, setLoading] = useState(true);

  const [exportLimit, setExportLimit] = useState<number>(0);

  const [exportSentiment, setExportSentiment] = useState<string>("all");

  useEffect(() => {
    if (!authLoading && !user) router.push("/login");

    const fetchHistory = async () => {
      try {
        const token = localStorage.getItem("token");
        const res = await reviewsApi.getUserHistory({
          params: { project_id: activeProject?.id || null },
          headers: { Authorization: `Bearer ${token}` },
        });
        setHistory(res.data);
      } catch (err) {
        console.error("History failed", err);
      } finally {
        setLoading(false);
      }
    };
    if (user) fetchHistory();
  }, [user, authLoading, activeProject, router]);

  const handleDownloadLogs = async () => {
    try {
      const token = localStorage.getItem("token");
      const url = activeProject
        ? `/api/export/excel/${activeProject.id}`
        : `/api/export/global/excel`;

      const res = await reportsApi.downloadCsv(url, {
        params: { sentiment: exportSentiment, limit: exportLimit },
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
    history,
    setHistory,
    loading,
    setLoading,
    exportLimit,
    setExportLimit,
    exportSentiment,
    setExportSentiment,
    handleDownloadLogs,
  };
}
