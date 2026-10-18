"use client";
import type {
  HeatmapDatum,
  KeywordCount,
  MonthlyDatum,
  RatingDatum,
  Stats,
  VersionDatum,
} from "@/types/domain";
import { useState } from "react";
export function useAnalyticsState() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [monthlyData, setMonthlyData] = useState<MonthlyDatum[]>([]);
  const [topIssues, setTopIssues] = useState<KeywordCount[]>([]);
  const [topPositiveIssues, setTopPositiveIssues] = useState<KeywordCount[]>(
    [],
  );
  const [versionData, setVersionData] = useState<VersionDatum[]>([]);
  const [versionNegativeData, setVersionNegativeData] = useState<
    VersionDatum[]
  >([]);
  const [heatmapData, setHeatmapData] = useState<HeatmapDatum[]>([]);
  const [ratingDist, setRatingDist] = useState<RatingDatum[]>([]);
  const [loading, setLoading] = useState(true);
  return {
    stats,
    setStats,
    monthlyData,
    setMonthlyData,
    topIssues,
    setTopIssues,
    topPositiveIssues,
    setTopPositiveIssues,
    versionData,
    setVersionData,
    versionNegativeData,
    setVersionNegativeData,
    heatmapData,
    setHeatmapData,
    ratingDist,
    setRatingDist,
    loading,
    setLoading,
  };
}
