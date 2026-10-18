import client from "@/lib/api/client";
import type { ActionResponse, AlertRule, Ticket } from "@/types/domain";
import type { AxiosRequestConfig } from "axios";

export function listAlerts(config?: AxiosRequestConfig) {
  return client.get<AlertRule[]>("/api/alerts", config);
}

export function listTickets(config?: AxiosRequestConfig) {
  return client.get<Ticket[]>("/api/tickets", config);
}

export function createAlert(data?: unknown, config?: AxiosRequestConfig) {
  return client.post<ActionResponse>("/api/alerts", data, config);
}

export function deleteApiAlertsById(
  id0: string | number | null | undefined,
  config?: AxiosRequestConfig,
) {
  return client.delete<ActionResponse>(`/api/alerts/${id0}`, config);
}

export function postApiTicketsForward(
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>("/api/tickets/forward", data, config);
}

export function postApiAlertsTestById(
  id0: string | number | null | undefined,
  data?: unknown,
  config?: AxiosRequestConfig,
) {
  return client.post<ActionResponse>(`/api/alerts/test/${id0}`, data, config);
}
