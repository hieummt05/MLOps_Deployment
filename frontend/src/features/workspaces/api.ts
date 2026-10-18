import client from "@/lib/api/client";
import type { ActionResponse, Project, SystemConfig } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function listProjects(config?: AxiosRequestConfig) {
  return client.get<Project[]>("/api/projects", config);
}

export function getSystemConfig(config?: AxiosRequestConfig) {
  return client.get<SystemConfig>("/api/system/config", config);
}

export function getApiProjectsById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.get<Project>(`/api/projects/${id0}`, config);
}

export function createProject(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<Project>("/api/projects", data, config);
}

export function deleteApiProjectsById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.delete<ActionResponse>(`/api/projects/${id0}`, config);
}

export function updateSystemConfig(
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>("/api/system/config", data, config);
}

export function postApiProjectsByIdModelConfig(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(
    `/api/projects/${id0}/model-config`,
    data,
    config,
  );
}

export function putApiProjectsByIdConfig(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.put<ActionResponse>(
    `/api/projects/${id0}/config`,
    data,
    config,
  );
}

export function postApiProjectsByIdResetStrategy(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(
    `/api/projects/${id0}/reset-strategy`,
    data,
    config,
  );
}
