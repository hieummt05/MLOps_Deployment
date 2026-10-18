import client from "@/lib/api/client";
import type {
  HeatmapDatum,
  KeywordCount,
  MonthlyDatum,
  RatingDatum,
  Stats,
  VersionDatum,
} from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function getStats(config?: AxiosRequestConfig) {
  return client.get<Stats>("/api/stats", config);
}

export function getMonthlyAnalytics(config?: AxiosRequestConfig) {
  return client.get<MonthlyDatum[]>("/api/monthly-analytics", config);
}

export function getApiAnalyticsTopIssues(config?: AxiosRequestConfig) {
  return client.get<KeywordCount[]>("/api/analytics/top-issues", config);
}

export function getApiAnalyticsTopPositiveIssues(config?: AxiosRequestConfig) {
  return client.get<KeywordCount[]>(
    "/api/analytics/top-positive-issues",
    config,
  );
}

export function getApiAnalyticsVersionSentiment(config?: AxiosRequestConfig) {
  return client.get<VersionDatum[]>("/api/analytics/version-sentiment", config);
}

export function getApiAnalyticsVersionNegativeSentiment(
  config?: AxiosRequestConfig,
) {
  return client.get<VersionDatum[]>(
    "/api/analytics/version-negative-sentiment",
    config,
  );
}

export function getApiAnalyticsHeatmap(config?: AxiosRequestConfig) {
  return client.get<HeatmapDatum[]>("/api/analytics/heatmap", config);
}

export function getApiAnalyticsRatingDistribution(config?: AxiosRequestConfig) {
  return client.get<RatingDatum[]>(
    "/api/analytics/rating-distribution",
    config,
  );
}
