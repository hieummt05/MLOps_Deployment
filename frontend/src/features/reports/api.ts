import client from "@/lib/api/client";
import type { AxiosRequestConfig } from "axios";

export function getApiExportReportById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.get<Blob>(`/api/export/report/${id0}`, config);
}

export function downloadCsv(url: string, config?: AxiosRequestConfig) {
  return client.get<Blob>(url, config);
}
