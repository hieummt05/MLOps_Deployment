"use client";
import { EMOTIONS, emotionName, emotionColor } from "@/types/domain";
import type { HubState } from "@/features/hub/hooks/useHubState";
export function useHubMetrics({monthlyData}: Pick<HubState,"monthlyData">) {
  const sentimentData = EMOTIONS.map(label => ({
    name: emotionName(label),
    value: (monthlyData || []).reduce((sum, row) => sum + (row[label] ?? 0), 0),
    color: emotionColor[label],
  })).filter(row => row.value > 0);

  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  return { sentimentData, days };
}
