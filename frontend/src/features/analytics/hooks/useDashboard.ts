"use client";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import * as analyticsApi from "@/features/analytics/api";
import type {
  HeatmapDatum,
  KeywordCount,
  MonthlyDatum,
  RatingDatum,
  Stats,
  VersionDatum,
} from "@/types/domain";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

export function useDashboard() {
  const { user } = useAuth();

  const { activeProject } = useProject();

  const router = useRouter();

  const [stats, setStats] = useState<Stats | null>(null);

  const [monthlyData, setMonthlyData] = useState<MonthlyDatum[]>([]);

  const [topIssues, setTopIssues] = useState<KeywordCount[]>([]);

  const [versionData, setVersionData] = useState<VersionDatum[]>([]);

  const [heatmapData, setHeatmapData] = useState<HeatmapDatum[]>([]);

  const [ratingDist, setRatingDist] = useState<RatingDatum[]>([]);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!activeProject) {
      router.push("/");
      return;
    }

    const fetchData = async () => {
      try {
        const token = localStorage.getItem("token");
        const headers = { Authorization: `Bearer ${token}` };
        const params = { project_id: activeProject.id };

        const [
          statsRes,
          analyticsRes,
          issuesRes,
          versionRes,
          heatmapRes,
          ratingRes,
        ] = await Promise.all([
          analyticsApi.getStats({ headers, params }),
          analyticsApi.getMonthlyAnalytics({ headers, params }),
          analyticsApi.getApiAnalyticsTopIssues({ headers, params }),
          analyticsApi.getApiAnalyticsVersionSentiment({ headers, params }),
          analyticsApi.getApiAnalyticsHeatmap({ headers, params }),
          analyticsApi.getApiAnalyticsRatingDistribution({ headers, params }),
        ]);

        setStats(statsRes.data);
        setMonthlyData(analyticsRes.data);
        setTopIssues(issuesRes.data || []);
        setVersionData(versionRes.data || []);
        setHeatmapData(heatmapRes.data || []);
        setRatingDist(ratingRes.data || []);
      } catch (err) {
        console.error("Failed to fetch dashboard data", err);
      } finally {
        setLoading(false);
      }
    };

    if (user && activeProject) {
      fetchData();
    }
  }, [user, activeProject, router]);

  const handlePrintReport = () => {
    window.print();
  };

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

  const formattedHeatmap = heatmapData.map((d) => ({
    ...d,
    dayName: days[d.day],
  }));
  return {
    user,
    activeProject,
    router,
    stats,
    setStats,
    monthlyData,
    setMonthlyData,
    topIssues,
    setTopIssues,
    versionData,
    setVersionData,
    heatmapData,
    setHeatmapData,
    ratingDist,
    setRatingDist,
    loading,
    setLoading,
    handlePrintReport,
    sentimentData,
    days,
    formattedHeatmap,
  };
}
