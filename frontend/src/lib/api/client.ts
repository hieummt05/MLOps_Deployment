import axios from "axios";

/** Same-origin requests use Next's existing /api rewrite. UI owns error display. */
const client = axios.create();
let session = new AbortController();
export function cancelSession() {
  session.abort();
  session = new AbortController();
}
client.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const signal = config.signal as AbortSignal | undefined;
    config.signal = signal ? AbortSignal.any([signal, session.signal]) : session.signal;
    const token = window.localStorage.getItem("token");
    if (token && !config.headers.Authorization)
      config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(undefined, (error) => {
  const token = typeof window !== "undefined" && localStorage.getItem("token");
  if (token && error.response?.status === 401 &&
      error.config?.headers.Authorization === "Bearer " + token &&
      !/\/(login|register|collect)(\/|$)/.test(error.config.url)) {
    window.dispatchEvent(new Event("session-expired"));
  }
  return Promise.reject(error);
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
