"use client";
import { useState } from "react";
export function useReportsState() {
  const [exportLimit, setExportLimit] = useState<number>(0);
  const [exportSentiment, setExportSentiment] = useState<string>("all");
  const [exportingReport, setExportingReport] = useState(false);
  return {
    exportLimit,
    setExportLimit,
    exportSentiment,
    setExportSentiment,
    exportingReport,
    setExportingReport,
  };
}
