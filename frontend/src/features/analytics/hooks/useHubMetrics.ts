"use client";
import { EMOTIONS, emotionName, emotionColor } from "@/types/domain";
import type { HubState } from "@/features/hub/hooks/useHubState";
import { formatLatency, formatPercent } from "@/lib/formatters/metrics";
import { useMemo } from "react";
export function useHubMetrics({
  activeProject,
  globalModel,
  modelOptions,
  selectedVersion,
  name,
  monthlyData,
}: Pick<
  HubState,
  | "activeProject"
  | "globalModel"
  | "modelOptions"
  | "selectedVersion"
  | "name"
  | "monthlyData"
>) {
  const selectedModelMetrics = useMemo(() => {
    const tier = (
      activeProject?.model_key ||
      globalModel ||
      "basic"
    ).toUpperCase();
    const model =
      modelOptions.find((m) => m.tier_label === tier) ||
      modelOptions.find((m) => m.version === selectedVersion) ||
      modelOptions.find((m) => m.current_stage === "Production") ||
      (modelOptions.length > 0 ? modelOptions[0] : null);

    if (model?.metrics)
      return {
        acc: formatPercent(model.metrics.accuracy),
        lat: formatLatency(model.metrics.latency),
      };
    return { acc: formatPercent(null), lat: formatLatency(null) };
  }, [modelOptions, selectedVersion, globalModel, activeProject]);

  const sentimentData = EMOTIONS.map(label => ({
    name: emotionName(label),
    value: (monthlyData || []).reduce((sum, row) => sum + (row[label] ?? 0), 0),
    color: emotionColor[label],
  })).filter(row => row.value > 0);

  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  return { selectedModelMetrics, sentimentData, days };
}
