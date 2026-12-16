"use client";

import {useProject} from "@/context/ProjectContext";
import { useAuth } from "@/context/AuthContext";
import * as analysisApi from "@/features/analysis/api";
import { apiErrorMessage } from "@/lib/api/client";
import type { CsvAnalysisResult } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useEffect, useState, useRef } from "react";
import type { BulkMode } from "@/types/domain";

export function useCsvAnalysis() {
  const { user, loading: authLoading } = useAuth();

  const {activeProject}=useProject();
  const projectId=activeProject?.id ?? 0;
  const [error,setError]=useState("");
  const pending=useRef<AbortController|null>(null);
  useEffect(()=>{
    setResults(null); setError(""); setAnalyzing(false); setFile(null);
    return ()=> pending.current?.abort();
  },[projectId]);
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
    setFile(e.target.files?.[0] ?? null);
    setError("");
    setResults(null);
    e.target.value = ""; // allow reselecting the same file after editing it
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setResults(null);
    setError("");
    const request=new AbortController();
    pending.current=request;
    setAnalyzing(true);
    const formData = new FormData();
    formData.append("file", file);
    try {
      const token = localStorage.getItem("token");
      const params: { project_id:number; apply_mode: BulkMode; model_key?: string } = {
        project_id:projectId,
        apply_mode: applyMode,
      };
      if (applyMode === "manual") params.model_key = tier;
      // Let axios set the multipart Content-Type (with boundary) automatically.
      const res = await analysisApi.analyzeCsv(formData, {
        params, signal:request.signal,
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!request.signal.aborted) setResults(res.data);
    } catch (err) {
      if (!request.signal.aborted) setError(apiErrorMessage(err,"Analysis failed. Please check the CSV and try again."));
    } finally {
      if (!request.signal.aborted) setAnalyzing(false);
    }
  };

  const handleDownloadResults = () => {
    if (!results || !results.results) return;
    const headers = ["id", "time", "text", "emotion", "tier", "escalations", "mode", "model_version", "path", "status", "router_version"];
    const csvContent = [
      headers.join(","),
      ...results.results.map((r) =>
        [
          r.id,
          `"${r.time}"`,
          `"${r.text.replace(/"/g, '""')}"`,
          r.emotion,
          r.tier ?? "",
          r.escalations ?? 0,
          results.apply_mode,
          r.model_version,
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
    user, error, activeProject,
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
