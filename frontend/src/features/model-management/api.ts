import client from "@/lib/api/client";
import type {
  ActionResponse,
  AirflowRun,
  Dataset,
  RegisteredModel,
  UploadPreview,
  WorkflowRun,
} from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function listModels(config?: AxiosRequestConfig) {
  return client.get<RegisteredModel[]>("/api/models", config);
}

export function listGithubRuns(config?: AxiosRequestConfig) {
  return client.get<WorkflowRun[]>("/api/github/runs", config);
}

export function promoteModel(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/deploy-model", data, config);
}

export function triggerDeployment(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/build-deploy", data, config);
}

export function listDatasets(config?: AxiosRequestConfig) {
  return client.get<Dataset[]>("/api/datasets", config);
}

export function listAirflowRuns(config?: AxiosRequestConfig) {
  return client.get<AirflowRun[]>("/api/airflow/runs", config);
}

export function previewTraining(data: FormData, config: AxiosRequestConfig) {
  return client.post<UploadPreview>("/api/datasets/preview", data, config);
}

export function triggerTraining(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/train", data, config);
}

export function getApiAirflowLogsById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.get<ActionResponse>(`/api/airflow/logs/${id0}`, config);
}
