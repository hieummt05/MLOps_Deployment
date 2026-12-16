"use client";

import { InstantAnalysisCard } from "@/features/analysis/components/InstantAnalysisCard";
import { HarvesterCard } from "@/features/connectors/components/HarvesterCard";
import { GlobalRoutingPanel } from "@/features/model-management/components/GlobalRoutingPanel";
import { WorkspaceGrid } from "@/features/workspaces/components/WorkspaceGrid";
import type { HubController } from "../hooks/useHubController";
export function GlobalHubView(
  props: Pick<
    HubController,
    | "setShowHarvestModal"
    | "harvestPlatform"
    | "setHarvestPlatform"
    | "harvestId" | "harvestNotice"
    | "setHarvestId"
    | "harvesting"
    | "handlePredict"
    | "review"
    | "setReview"
    | "predicting"
    | "predictionError"
    | "prediction"
    | "applyMode"
    | "handleSaveGlobalModel"
    | "savingGlobalModel"
    | "setApplyMode"
    | "name"
    | "desc"
    | "setGlobalModel"
    | "globalModel"
    | "setShowCreate"
    | "projects"
    | "setProjects"
    | "setActiveProject"
  >,
) {
  return (
    <div className="space-y-16">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <HarvesterCard {...props} />

        <InstantAnalysisCard {...props} />
      </div>

      {props.harvestNotice && <p role="status">{props.harvestNotice}</p>}
      <GlobalRoutingPanel {...props} />

      <WorkspaceGrid {...props} />
    </div>
  );
}
