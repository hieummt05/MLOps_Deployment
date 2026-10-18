"use client";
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

  const sentimentData = [
    {
      name: "Positive",
      value: (monthlyData || []).reduce(
        (acc, curr) => acc + (curr?.positive || 0),
        0,
      ),
      color: "#10b981",
    },
    {
      name: "Negative",
      value: (monthlyData || []).reduce(
        (acc, curr) => acc + (curr?.negative || 0),
        0,
      ),
      color: "#ef4444",
    },
    {
      name: "Neutral",
      value: (monthlyData || []).reduce(
        (acc, curr) => acc + (curr?.neutral || 0),
        0,
      ),
      color: "#6366f1",
    },
  ].filter((d) => d.value > 0);

  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  return { selectedModelMetrics, sentimentData, days };
}
