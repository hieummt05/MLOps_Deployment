import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { PredictionResultPanel } from "./PredictionResultPanel";

it("renders the actual prediction while unavailable model metrics stay unavailable", () => {
  render(
    <PredictionResultPanel
      prediction={{ emotion: "joy", confidence: 0.95 }}
      selectedVersion="7"
      selectedModelMetrics={{ acc: "Chưa có dữ liệu", lat: "Chưa có dữ liệu" }}
    />,
  );
  expect(screen.getByText(/joy/i)).toBeVisible();
  expect(screen.getAllByText("Chưa có dữ liệu")).toHaveLength(1);
  expect(screen.queryByText("94.2%")).not.toBeInTheDocument();
  expect(screen.queryByText("42ms")).not.toBeInTheDocument();
});

it("shows one emotion and tier without legacy sentiment", () => {
  render(
    <PredictionResultPanel
      prediction={{
        emotion: "no_emotion",
        confidence: 0,
        tier: "basic",
        model_version: "1",
        model_info: { inference_time_ms: 12.25 },
      }}
      selectedVersion="7"
      selectedModelMetrics={{ acc: "94.2%", lat: "42ms" }}
    />,
  );
  expect(screen.getByText("no emotion")).toBeVisible();
  expect(screen.queryByText(/neutral|derived sentiment/i)).not.toBeInTheDocument();
  expect(screen.getByText("basic")).toBeVisible();
  expect(screen.getByText("1")).toBeVisible();
  expect(screen.queryByText("94.2%")).not.toBeInTheDocument();
});

it("shows Basic as the serving tier when VIP was tried but failed", () => {
  render(
    <PredictionResultPanel
      prediction={{
        emotion: "anger",
        confidence: 0,
        status: "degraded",
        routing: {
          basic_score: 0.7,
          threshold: 0.95,
          attempted_tiers: ["basic", "vip"],
          final_tier: "basic",
        },
      }}
      selectedVersion="1"
      selectedModelMetrics={{ acc: "N/A", lat: "N/A" }}
    />,
  );

  expect(screen.getByText("Attempted: basic → vip")).toBeVisible();
  expect(screen.getByText("Served by: basic")).toBeVisible();
  expect(screen.getByText("Basic score: 0.7000 · Threshold: 0.95")).toBeVisible();
  expect(screen.getByText("Used fallback result")).toBeVisible();
});
