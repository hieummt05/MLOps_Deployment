import axios from "axios";

/** Same-origin requests use Next's existing /api rewrite. UI owns error display. */
const client = axios.create();
client.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = window.localStorage.getItem("token");
    if (token && !config.headers.Authorization)
      config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function apiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<{ detail?: unknown }>(error)) {
    const detail = error.response?.data?.detail;
    return typeof detail === "string" && detail ? detail : fallback;
  }
  return error instanceof Error ? error.message : fallback;
}

export function apiErrorStatus(error: unknown): number | undefined {
  return axios.isAxiosError(error) ? error.response?.status : undefined;
}

export default client;
