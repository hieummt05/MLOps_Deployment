import client from "@/lib/api/client";
import type {
  CsvAnalysisResult,
  PredictionResult,
  TierPrediction,
} from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function predictReview(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<PredictionResult>("/api/predict", data, config);
}

export function analyzeCsv(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<CsvAnalysisResult>("/api/analyze-csv", data, config);
}

export function compareTiers(config?: AxiosRequestConfig) {
  return client.get<Record<string, TierPrediction>>(
    "/api/compare-tiers",
    config,
  );
}
