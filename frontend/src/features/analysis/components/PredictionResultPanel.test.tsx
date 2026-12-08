import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { PredictionResultPanel } from "./PredictionResultPanel";

it("renders the actual prediction while unavailable model metrics stay unavailable", () => {
  render(
    <PredictionResultPanel
      prediction={{ sentiment: "positive", confidence: 0.95 }}
      selectedVersion="7"
      selectedModelMetrics={{ acc: "Chưa có dữ liệu", lat: "Chưa có dữ liệu" }}
    />,
  );
  expect(screen.getByText(/positive/i)).toBeVisible();
  expect(screen.getAllByText("Chưa có dữ liệu")).toHaveLength(2);
  expect(screen.queryByText("94.2%")).not.toBeInTheDocument();
  expect(screen.queryByText("42ms")).not.toBeInTheDocument();
});

it("shows MLflow emotions and tier instead of treating mixed as neutral-only", () => {
  render(
    <PredictionResultPanel
      prediction={{
        sentiment: "neutral",
        confidence: 0,
        sentiment_source: "derived_from_emotion",
        sentiment_projection: "mixed",
        emotion_labels: ["joy", "anger"],
        tier: "basic",
        model_version: "1",
        model_info: { inference_time_ms: 12.25 },
      }}
      selectedVersion="7"
      selectedModelMetrics={{ acc: "94.2%", lat: "42ms" }}
    />,
  );
  expect(screen.getByText("joy, anger")).toBeVisible();
  expect(screen.getByText("Derived sentiment: neutral (mixed emotions)")).toBeVisible();
  expect(screen.getByText("basic")).toBeVisible();
  expect(screen.getByText("v1")).toBeVisible();
  expect(screen.queryByText("94.2%")).not.toBeInTheDocument();
});

it("shows Basic as the serving tier when VIP was tried but failed", () => {
  render(
    <PredictionResultPanel
      prediction={{
        sentiment: "negative",
        confidence: 0,
        emotion_labels: ["anger"],
        status: "degraded",
        routing: {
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
  expect(screen.getByText("Used fallback result")).toBeVisible();
});