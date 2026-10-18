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
