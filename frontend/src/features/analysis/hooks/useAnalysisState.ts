"use client";
import type { PredictionResult } from "@/types/domain";
import { useState } from "react";
export function useAnalysisState() {
  const [review, setReview] = useState("");
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [predicting, setPredicting] = useState(false);
  return {
    review,
    setReview,
    prediction,
    setPrediction,
    predicting,
    setPredicting,
  };
}
