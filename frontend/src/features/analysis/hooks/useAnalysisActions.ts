"use client";
import {useState, useRef, useEffect} from "react";
import {apiErrorMessage} from "@/lib/api/client";
import * as analysisApi from "@/features/analysis/api";
import type { HubActionContext } from "@/features/hub/types";
export function useAnalysisActions({
  review,
  setPredicting,
  setPrediction,
  activeProject,
  fetchData,
}: Pick<
  HubActionContext,
  | "review"
  | "setPredicting"
  | "setPrediction"
  | "activeProject"
  | "fetchData"
>) {
  const [predictionError,setError]=useState("");
  const pending = useRef<AbortController | null>(null);
  useEffect(() => {
    if (pending.current) {
      pending.current.abort();
      pending.current = null;
      setPredicting(false);
      setPrediction(null);
      setError("");
    }
    return () => pending.current?.abort();
  }, [activeProject?.id, setPrediction, setPredicting]);
  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!review.trim()) return;
    pending.current?.abort();
    const request = new AbortController();
    pending.current = request;
    setPredicting(true);
    setPrediction(null);
    setError("");
    try {
      const token = localStorage.getItem("token");
      const response = await analysisApi.predictReview(null, {
        signal: request.signal,
        params: {
          review_text: review,
          project_id: activeProject?.id || 0,
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      if (request.signal.aborted) return;
      setPrediction(response.data);
      fetchData();
    } catch (err) {
      if (!request.signal.aborted) setError(apiErrorMessage(err,"Model unavailable. Please retry."));
    } finally {
      if (!request.signal.aborted) setPredicting(false);
    }
  };
  return { handlePredict, predictionError };
}
