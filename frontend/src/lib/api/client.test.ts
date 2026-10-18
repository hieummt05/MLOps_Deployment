import { AxiosError, AxiosHeaders } from "axios";
import { afterEach, expect, it, vi } from "vitest";
import client, { apiErrorMessage, apiErrorStatus } from "./client";

afterEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
});

it("attaches the existing bearer token without sending a network request", async () => {
  localStorage.setItem("token", "test-token");
  const adapter = vi.fn(async (config) => ({
    data: { ok: true },
    status: 200,
    statusText: "OK",
    headers: {},
    config,
  }));
  await client.get("/api/projects", { adapter });
  expect(adapter.mock.calls[0][0].headers.Authorization).toBe(
    "Bearer test-token",
  );
});

it("normalizes API errors without logging out or navigating", () => {
  const config = { headers: new AxiosHeaders() };
  const error = new AxiosError("Unauthorized", "401", config, null, {
    data: { detail: "Expired" },
    status: 401,
    statusText: "Unauthorized",
    headers: {},
    config,
  });
  expect(apiErrorMessage(error, "fallback")).toBe("Expired");
  expect(apiErrorStatus(error)).toBe(401);
  expect(apiErrorMessage({}, "fallback")).toBe("fallback");
});
