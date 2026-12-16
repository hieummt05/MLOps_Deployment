"use client";
import type { HubActionContext } from "@/features/hub/types";
import * as reportsApi from "@/features/reports/api";

export function useReportsActions({
  activeProject,
  exportSentiment,
  exportLimit,
  name,
  setExportingReport,
}: Pick<
  HubActionContext,
  | "activeProject"
  | "exportSentiment"
  | "exportLimit"
  | "name"
  | "setExportingReport"
>) {
  const handleExport = async (type: "excel" | "pdf") => {
    try {
      const token = localStorage.getItem("token");
      // Fix: If no activeProject, use global export endpoint
      const url = activeProject
        ? `/api/export/excel/${activeProject.id}`
        : `/api/export/global/excel`;

      const response = await reportsApi.downloadCsv(url, {
        params: { scope: "monitoring", sentiment: exportSentiment, limit: exportLimit },
        headers: { Authorization: `Bearer ${token}` },
        responseType: "blob",
      });

      const downloadUrl = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = downloadUrl;
      const filename = activeProject
        ? `Project_${activeProject.name}_Logs.csv`
        : `Global_Intelligence_Logs.csv`;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error("Export failed", err);
      alert("Export failed. Please ensure you are authorized.");
    }
  };

  const handleDownloadReport = () => {
    setExportingReport(true);
    // Simple delay to show loading state before print dialog
    setTimeout(() => {
      window.print();
      setExportingReport(false);
    }, 1000);
  };
  const handleBackendReport = async () => {
    if (!activeProject) return;
    setExportingReport(true);
    try {
      const token = localStorage.getItem("token");
      const res = await reportsApi.getApiExportReportById(activeProject!.id, {
        headers: { Authorization: `Bearer ${token}` },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `SaaS_Report_${activeProject.name}.html`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch {
      alert("Backend Report failed");
    } finally {
      setExportingReport(false);
    }
  };
  return { handleExport, handleDownloadReport, handleBackendReport };
}
