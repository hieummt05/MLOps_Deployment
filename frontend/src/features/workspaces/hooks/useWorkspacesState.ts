"use client";
import type { Project } from "@/types/domain";
import { useState } from "react";
export function useWorkspacesState() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [monitorType, setMonitorType] = useState<"webhook" | "crawler">(
    "crawler",
  );
  const [appId, setAppId] = useState("");
  const [creating, setCreating] = useState(false);
  const [globalModel, setGlobalModel] = useState("basic");
  const [applyMode, setApplyMode] = useState<"manual" | "auto">("manual");
  const [savingGlobalModel, setSavingGlobalModel] = useState(false);
  const [savingWsModel, setSavingWsModel] = useState(false);
  return {
    projects,
    setProjects,
    showCreate,
    setShowCreate,
    name,
    setName,
    desc,
    setDesc,
    monitorType,
    setMonitorType,
    appId,
    setAppId,
    creating,
    setCreating,
    globalModel,
    setGlobalModel,
    applyMode,
    setApplyMode,
    savingGlobalModel,
    setSavingGlobalModel,
    savingWsModel,
    setSavingWsModel,
  };
}
