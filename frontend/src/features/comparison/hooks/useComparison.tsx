"use client";
import { useAuth } from "@/context/AuthContext";
import * as analysisApi from "@/features/analysis/api";
import * as modelManagementApi from "@/features/model-management/api";
import type { RegisteredModel, TierPrediction } from "@/types/domain";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

export function useComparison() {
  const { user, loading: authLoading } = useAuth();

  const router = useRouter();

  const [models, setModels] = useState<RegisteredModel[]>([]);

  const [loadingModels, setLoadingModels] = useState(true);

  const [compareText, setCompareText] = useState("");

  const [results, setResults] = useState<Record<string, TierPrediction> | null>(
    null,
  );

  const [comparing, setComparing] = useState(false);

  const fetchData = useCallback(async () => {
    try {
      const token = localStorage.getItem("token");
      const res = await modelManagementApi.listModels({
        headers: { Authorization: `Bearer ${token}` },
      });
      setModels(res.data || []);
    } catch (err) {
      console.error("Failed to fetch models for benchmarking", err);
    } finally {
      setLoadingModels(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && !user) router.push("/login");
    if (user) fetchData();
  }, [user, authLoading, router, fetchData]);

  const benchmarkData = useMemo(() => {
    return models.map((m) => ({
      name: m.tier_label,
      key: m.name.replace("Sentiment_", "").replace("_Model", "").toLowerCase(),
      accuracy: m.metrics?.accuracy ?? null,
      f1: m.metrics?.f1 ?? null,
      latency: m.metrics?.latency ?? null,
      version: m.version,
    }));
  }, [models]);

  const handleCompare = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!compareText.trim()) return;
    setComparing(true);
    try {
      const token = localStorage.getItem("token");
      const res = await analysisApi.compareTiers({
        params: { review_text: compareText },
        headers: { Authorization: `Bearer ${token}` },
      });
      setResults(res.data);
    } catch (err) {
      alert("Cross-tier analysis failed. Ensure all model pods are running.");
    } finally {
      setComparing(false);
    }
  };

  return {
    user,
    authLoading,
    router,
    models,
    setModels,
    loadingModels,
    setLoadingModels,
    compareText,
    setCompareText,
    results,
    setResults,
    comparing,
    setComparing,
    fetchData,
    benchmarkData,
    handleCompare,
  };
}
