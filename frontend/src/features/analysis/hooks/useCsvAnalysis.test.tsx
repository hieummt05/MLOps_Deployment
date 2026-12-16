import { act, renderHook } from "@testing-library/react";
import { AxiosHeaders } from "axios";
import { beforeEach, expect, it, vi } from "vitest";
import * as api from "../api";
import { useCsvAnalysis } from "./useCsvAnalysis";

const { push } = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({
    user: { username: "alice", role: "user" },
    loading: false,
  }),
}));
vi.mock("@/context/ProjectContext",()=>({useProject:()=>({activeProject:null})}));
vi.mock("../api", () => ({ analyzeCsv: vi.fn() }));

beforeEach(() => {
  vi.clearAllMocks();
  vi.spyOn(window, "alert").mockImplementation(() => {});
});

it("submits the existing CSV multipart/query contract and displays results", async () => {
  const payload = {
    summary: { joy: 1, sadness: 0, anger: 0, surprise: 0, fear: 0, disgust: 0, contempt: 0, no_emotion: 0 },
    results: [],
    total: 1,
    processed: 1,
    tier_distribution: { basic: 1 },
    escalations_total: 0,
    escalation_rate: 0,
    apply_mode: "manual" as const,
    manual_tier: "basic",
  };
  vi.mocked(api.analyzeCsv).mockResolvedValue({
    data: payload,
    status: 200,
    statusText: "OK",
    headers: {},
    config: { headers: new AxiosHeaders() },
  });
  const { result } = renderHook(() => useCsvAnalysis());
  act(() => {
    result.current.setFile(new File(["text\ngood"], "sample.csv"));
    result.current.setApplyMode("manual");
  });
  await act(async () => {
    await result.current.handleUpload({
      preventDefault: vi.fn(),
    } as unknown as React.FormEvent);
  });
  expect(result.current.results).toEqual(payload);
  const [body, config] = vi.mocked(api.analyzeCsv).mock.calls[0];
  expect(body).toBeInstanceOf(FormData);
  expect(config?.params).toEqual({ project_id:0, apply_mode: "manual", model_key: "basic" });
  expect(result.current.analyzing).toBe(false);
});

it("does not submit without a file", async () => {
  const { result } = renderHook(() => useCsvAnalysis());
  await act(async () => {
    await result.current.handleUpload({
      preventDefault: vi.fn(),
    } as unknown as React.FormEvent);
  });
  expect(api.analyzeCsv).not.toHaveBeenCalled();
});

it("defaults to Auto Routing without sending a fixed tier", async () => {
  vi.mocked(api.analyzeCsv).mockResolvedValueOnce({ data: {} } as Awaited<ReturnType<typeof api.analyzeCsv>>);
  const { result } = renderHook(() => useCsvAnalysis());
  act(() => {
    result.current.setFile(new File(["text\ngood"], "sample.csv"));
    result.current.setTier("vip");
  });
  await act(async () => {
    await result.current.handleUpload({ preventDefault: vi.fn() } as unknown as React.FormEvent);
  });
  expect(vi.mocked(api.analyzeCsv).mock.calls[0][1]?.params).toEqual({ project_id:0, apply_mode: "router" });
});
