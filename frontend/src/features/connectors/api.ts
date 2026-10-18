import client from "@/lib/api/client";
import type { ActionResponse, Connector } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function postApiConnectors(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/connectors", data, config);
}

export function getApiConnectorsHarvest(config?: AxiosRequestConfig) {
  return client.get<Blob>("/api/connectors/harvest", config);
}

export function getApiConnectors(config?: AxiosRequestConfig) {
  return client.get<Connector[]>("/api/connectors", config);
}

export function postApiConnectorsSyncById(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(
    `/api/connectors/sync/${id0}`,
    data,
    config,
  );
}

export function deleteApiConnectorsById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.delete<ActionResponse>(`/api/connectors/${id0}`, config);
}

export function postApiCollectById(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(`/api/collect/${id0}`, data, config);
}
