import client from "@/lib/api/client";
import type { ActionResponse } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function login(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/login", data, config);
}

export function postApiRegisterUsernameByIdPasswordByIdRoleUser(
  id0: string | number | null | undefined,
  id1: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(
    `/api/register?username=${id0}&password=${id1}&role=user`,
    data,
    config,
  );
}
