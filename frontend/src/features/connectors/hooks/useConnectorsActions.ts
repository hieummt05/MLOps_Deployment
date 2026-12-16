"use client";
import {useState} from "react";
import * as connectorsApi from "@/features/connectors/api";
import type { HubActionContext } from "@/features/hub/types";
export function useConnectorsActions({
  harvestId,
  setHarvesting,
  harvestPlatform,
  harvestLimit,
  setShowHarvestModal,
}: Pick<
  HubActionContext,
  | "harvestId"
  | "setHarvesting"
  | "harvestPlatform"
  | "harvestLimit"
  | "setShowHarvestModal"
>) {
  const [harvestNotice,setNotice]=useState("");
  const handleHarvest = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!harvestId.trim()) return;
    setNotice("");
    setHarvesting(true);
    try {
      const token = localStorage.getItem("token");
      const res = await connectorsApi.getApiConnectorsHarvest({
        params: {
          platform: harvestPlatform,
          app_id: harvestId,
          limit: harvestLimit,
        },
        headers: { Authorization: `Bearer ${token}` },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute(
        "download",
        `${harvestPlatform}_harvest.csv`,
      );
      document.body.appendChild(link);
      link.click();
      link.remove();
      setNotice(harvestPlatform+" · US · Downloaded "+res.headers["x-review-count"]+" of up to "+harvestLimit+" reviews.");
      setShowHarvestModal(false);
    } catch (err) {
      alert("Harvest failed");
    } finally {
      setHarvesting(false);
    }
  };
  return { handleHarvest, harvestNotice };
}
