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
  return client.post<{job_id:string}>(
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
export type Job={_id:string;job_id:string;connector_id:number;status:string;total:number;processed:number;saved:number;inserted?:number;updated?:number;skipped?:number;errors:number;message?:string};
export type StoreInfo={platform:string;app_id:string;strategy:string;epoch:string;last_sync:string|null;job:Job|null};
export const validateApp=(config:AxiosRequestConfig)=>client.get("/api/connectors/validate",config);
export const getJob=(id:string,config:AxiosRequestConfig)=>client.get<Job>("/api/connectors/jobs/"+id,config);
export const sourceInfo=(config:AxiosRequestConfig)=>client.get<StoreInfo>("/api/connectors/source",config);
