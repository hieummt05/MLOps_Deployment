import { act, renderHook } from "@testing-library/react";
import { AxiosHeaders } from "axios";
import { beforeEach, expect, it, vi } from "vitest";
import { useAnalysisActions } from "./useAnalysisActions";
import * as api from "../api";

vi.mock("../api", () => ({ predictReview: vi.fn() }));
beforeEach(() => vi.clearAllMocks());

function context() {
  return {
    review: "I love the app",
    activeProject: null,
    selectedVersion: "Production",
    setPredicting: vi.fn(),
    setPrediction: vi.fn(),
    fetchData: vi.fn(async () => {}),
  };
}

it("preserves the single-comment query contract, result and refresh sequence", async () => {
  const data = { sentiment: "positive" as const, confidence: 0.95 };
  vi.mocked(api.predictReview).mockResolvedValue({
    data,
    status: 200,
    statusText: "OK",
    headers: {},
    config: { headers: new AxiosHeaders() },
  });
  const ctx = context();
  const { result } = renderHook(() => useAnalysisActions(ctx));
  await act(async () => {
    await result.current.handlePredict({
      preventDefault: vi.fn(),
    } as unknown as React.FormEvent);
  });
  expect(vi.mocked(api.predictReview).mock.calls[0][1]?.params).toEqual({
    review_text: "I love the app",
    project_id: 0,
    model_version: "Production",
  });
  expect(ctx.setPrediction).toHaveBeenLastCalledWith(data);
  expect(ctx.fetchData).toHaveBeenCalledOnce();
  expect(ctx.setPredicting.mock.calls).toEqual([[true], [false]]);
});

it("does not submit empty text", async () => {
  const ctx = { ...context(), review: "   " };
  const { result } = renderHook(() => useAnalysisActions(ctx));
  await act(async () => {
    await result.current.handlePredict({
      preventDefault: vi.fn(),
    } as unknown as React.FormEvent);
  });
  expect(api.predictReview).not.toHaveBeenCalled();
});

it("clears loading after a service error without reporting fabricated success", async () => {
  vi.mocked(api.predictReview).mockRejectedValue(new Error("offline"));
  vi.spyOn(console, "error").mockImplementation(() => {});
  const ctx = context();
  const { result } = renderHook(() => useAnalysisActions(ctx));
  await act(async () => {
    await result.current.handlePredict({
      preventDefault: vi.fn(),
    } as unknown as React.FormEvent);
  });
  expect(ctx.setPrediction).toHaveBeenCalledWith(null);
  expect(ctx.fetchData).not.toHaveBeenCalled();
  expect(ctx.setPredicting).toHaveBeenLastCalledWith(false);
});
