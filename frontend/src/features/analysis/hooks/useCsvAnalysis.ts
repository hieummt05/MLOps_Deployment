"use client";

import { useAuth } from "@/context/AuthContext";
import * as analysisApi from "@/features/analysis/api";
import { apiErrorMessage, apiErrorStatus } from "@/lib/api/client";
import type { CsvAnalysisResult } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { BulkMode } from "@/types/domain";

export function useCsvAnalysis() {
  const { user, loading: authLoading } = useAuth();

  const router = useRouter();

  const [file, setFile] = useState<File | null>(null);

  const [results, setResults] = useState<CsvAnalysisResult | null>(null);

  const [analyzing, setAnalyzing] = useState(false);

  const [applyMode, setApplyMode] = useState<BulkMode>("router");

  const [tier, setTier] = useState("basic");

  useEffect(() => {
    if (!authLoading && !user) router.push("/login");
  }, [user, authLoading, router]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) setFile(e.target.files[0]);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setResults(null);
    setAnalyzing(true);
    const formData = new FormData();
    formData.append("file", file);
    try {
      const token = localStorage.getItem("token");
      const params: { apply_mode: BulkMode; model_key?: string } = {
        apply_mode: applyMode,
      };
      if (applyMode === "manual") params.model_key = tier;
      // Let axios set the multipart Content-Type (with boundary) automatically.
      const res = await analysisApi.analyzeCsv(formData, {
        params,
        headers: { Authorization: `Bearer ${token}` },
      });
      setResults(res.data);
    } catch (err) {
      if (apiErrorStatus(err) === 401) {
        alert("Your session has expired. Please log in again.");
        localStorage.removeItem("token");
        router.push("/login");
      } else {
        alert(
          apiErrorMessage(
            err,
            "Analysis failed. Please check the CSV and try again.",
          ),
        );
      }
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDownloadResults = () => {
    if (!results || !results.results) return;
    const headers = ["id", "time", "text", "sentiment", "tier", "escalations", "mode", "emotions", "path", "status", "router_version"];
    const csvContent = [
      headers.join(","),
      ...results.results.map((r) =>
        [
          r.id,
          `"${r.time}"`,
          `"${r.text.replace(/"/g, '""')}"`,
          r.sentiment,
          r.tier ?? "",
          r.escalations ?? 0,
          results.apply_mode,
          r.emotion_labels?.join(";") ?? "",
          r.routing?.attempted_tiers.join(" -> ") ?? r.tier,
          r.status ?? "",
          r.routing?.router_version ?? "",
        ].join(","),
      ),
    ].join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute(
      "download",
      `analysis_results_${new Date().getTime()}.csv`,
    );
    document.body.appendChild(link);
    link.click();
    link.remove();
  };
  return {
    user,
    authLoading,
    router,
    file,
    setFile,
    results,
    setResults,
    analyzing,
    setAnalyzing,
    applyMode,
    setApplyMode,
    tier,
    setTier,
    handleFileChange,
    handleUpload,
    handleDownloadResults,
  };
}
