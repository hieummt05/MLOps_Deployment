"use client";
import * as analysisApi from "@/features/analysis/api";
import type { HubActionContext } from "@/features/hub/types";
export function useAnalysisActions({
  review,
  setPredicting,
  setPrediction,
  activeProject,
  selectedVersion,
  fetchData,
}: Pick<
  HubActionContext,
  | "review"
  | "setPredicting"
  | "setPrediction"
  | "activeProject"
  | "selectedVersion"
  | "fetchData"
>) {
  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!review.trim()) return;
    setPredicting(true);
    setPrediction(null);
    try {
      const token = localStorage.getItem("token");
      const response = await analysisApi.predictReview(null, {
        params: {
          review_text: review,
          project_id: activeProject?.id || 0,
          model_version: selectedVersion,
        },
        headers: { Authorization: `Bearer ${token}` },
      });
      setPrediction(response.data);
      fetchData();
    } catch (err) {
      console.error("Prediction failed", err);
    } finally {
      setPredicting(false);
    }
  };
  return { handlePredict };
}
