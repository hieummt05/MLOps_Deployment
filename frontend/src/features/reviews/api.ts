import client from "@/lib/api/client";
import type { ActionResponse, AuditLog, Review } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function getHistory(config?: AxiosRequestConfig) {
  return client.get<Review[]>("/api/history", config);
}

export function getAuditLogs(config?: AxiosRequestConfig) {
  return client.get<AuditLog[]>("/api/audit-logs", config);
}

export type AuditDataset = {name: string; count: number};
export function auditDatasets(project_id: number, signal: AbortSignal) {
  return client.get<AuditDataset[]>("/api/correction/datasets", { params: { project_id }, signal });
}

export function postApiCorrectionSubmitAudit(
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse & { total: number; skipped: number }>(
    "/api/correction/submit-audit",
    data,
    config,
  );
}

export interface HistoryPage {
  items: Review[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export function getUserHistory(config?: AxiosRequestConfig) {
  return client.get<HistoryPage | Review[]>("/api/user-history", config);
}

export function correctEmotion(config: AxiosRequestConfig) {
  return client.post("/api/correction", null, config);
}
