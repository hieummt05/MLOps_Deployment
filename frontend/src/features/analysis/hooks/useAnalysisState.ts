"use client";
import type { PredictionResult, RegisteredModel } from "@/types/domain";
import { useState } from "react";
export function useAnalysisState() {
  const [review, setReview] = useState("");
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [predicting, setPredicting] = useState(false);
  const [selectedVersion, setSelectedVersion] = useState("Production");
  const [modelOptions, setModelOptions] = useState<RegisteredModel[]>([]);
  return {
    review,
    setReview,
    prediction,
    setPrediction,
    predicting,
    setPredicting,
    selectedVersion,
    setSelectedVersion,
    modelOptions,
    setModelOptions,
  };
}
