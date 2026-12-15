import client from "@/lib/api/client";
import type { ActionResponse } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function login(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/login", data, config);
}

export function register(data: FormData) {
  return client.post<{ username: string; role: "user" | "admin" }>("/api/register", data);
}
