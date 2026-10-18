"use client";
import { useState } from "react";
export function useConnectorsState() {
  const [harvestId, setHarvestId] = useState("");
  const [harvestPlatform, setHarvestPlatform] = useState("Google Play");
  const [harvesting, setHarvesting] = useState(false);
  const [showHarvestModal, setShowHarvestModal] = useState(false);
  const [harvestLimit, setHarvestLimit] = useState(500);
  return {
    harvestId,
    setHarvestId,
    harvestPlatform,
    setHarvestPlatform,
    harvesting,
    setHarvesting,
    showHarvestModal,
    setShowHarvestModal,
    harvestLimit,
    setHarvestLimit,
  };
}
