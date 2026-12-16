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

  const [compareText, setCompareText] = useState("");

  const [results, setResults] = useState<Record<string, TierPrediction> | null>(
    null,
  );

  const [comparing, setComparing] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) router.push("/login");
  }, [user,authLoading,router]);

  const handleCompare = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!compareText.trim()) return;
    setResults(null);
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
    compareText,
    setCompareText,
    results,
    setResults,
    comparing,
    setComparing,
    handleCompare,
  };
}
