"use client";
import * as connectorsApi from "@/features/connectors/api";
import type { HubActionContext } from "@/features/hub/types";
import * as workspacesApi from "@/features/workspaces/api";
import { apiErrorMessage } from "@/lib/api/client";
export function useWorkspacesActions({
  setCreating,
  name,
  desc,
  monitorType,
  appId,
  setProjects,
  projects,
  setShowCreate,
  setName,
  setDesc,
  setAppId,
  setActiveProject,
  router,
  setSavingGlobalModel,
  applyMode,
  globalModel,
  fetchData,
  activeProject,
  setSavingWsModel,
}: Pick<
  HubActionContext,
  | "setCreating"
  | "name"
  | "desc"
  | "monitorType"
  | "appId"
  | "setProjects"
  | "projects"
  | "setShowCreate"
  | "setName"
  | "setDesc"
  | "setAppId"
  | "setActiveProject"
  | "router"
  | "setSavingGlobalModel"
  | "applyMode"
  | "globalModel"
  | "fetchData"
  | "activeProject"
  | "setSavingWsModel"
>) {
  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const token = localStorage.getItem("token");
      const res = await workspacesApi.createProject(null, {
        params: { name, description: desc, monitor_type: monitorType },
        headers: { Authorization: `Bearer ${token}` },
      });
      const project = res.data;
      if (monitorType === "crawler" && appId) {
        await connectorsApi.postApiConnectors(null, {
          params: {
            platform: "Google Play",
            app_id: appId,
            project_id: project.id,
          },
          headers: { Authorization: `Bearer ${token}` },
        });
      }
      setProjects([...projects, project]);
      setShowCreate(false);
      setName("");
      setDesc("");
      setAppId("");
      setActiveProject(project);
      router.push(`/admin/connectors?mode=${monitorType}&id=${project.id}`);
    } catch (err) {
      alert(apiErrorMessage(err, "Failed to create project"));
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteProject = async (id: number) => {
    if (!confirm("Delete this project? All data will be lost.")) return;
    try {
      const token = localStorage.getItem("token");
      await workspacesApi.deleteApiProjectsById(id, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setProjects(projects.filter((p) => p.id !== id));
      setActiveProject(null);
    } catch (err) {
      alert("Delete failed");
    }
  };

  const handleSaveGlobalModel = async () => {
    setSavingGlobalModel(true);
    try {
      const token = localStorage.getItem("token");
      // Auto mode -> let the gateway route+escalate per comment; Manual -> pin one tier
      const params =
        applyMode === "auto"
          ? { apply_mode: "auto" }
          : { model_key: globalModel };
      await workspacesApi.updateSystemConfig(null, {
        params,
        headers: { Authorization: `Bearer ${token}` },
      });
      alert(
        applyMode === "auto"
          ? "Auto Apply enabled: each comment is routed to the cheapest capable tier, escalating to a stronger tier when confidence is low."
          : `Successfully routed all future predictions to ${globalModel.toUpperCase()} model.`,
      );
      fetchData();
    } catch (err) {
      alert(
        "Failed to apply global model. You might not have admin permission.",
      );
    } finally {
      setSavingGlobalModel(false);
    }
  };

  const saveWorkspaceModel = async (params: {
    apply_mode?: string;
    model_key?: string;
  }) => {
    if (!activeProject) return;
    setSavingWsModel(true);
    try {
      const token = localStorage.getItem("token");
      const res = await workspacesApi.postApiProjectsByIdModelConfig(
        activeProject.id,
        null,
        {
          params,
          headers: { Authorization: `Bearer ${token}` },
        },
      );
      const updated = {
        ...activeProject,
        apply_mode: res.data.apply_mode,
        model_key: res.data.model_key,
      };
      setActiveProject(updated);
      setProjects((prev) =>
        prev.map((p) =>
          p.id === updated.id
            ? {
                ...p,
                apply_mode: updated.apply_mode,
                model_key: updated.model_key,
              }
            : p,
        ),
      );
    } catch (err) {
      alert(
        "Failed to update this workspace's model. You might not have access.",
      );
    } finally {
      setSavingWsModel(false);
    }
  };
  return {
    handleCreate,
    handleDeleteProject,
    handleSaveGlobalModel,
    saveWorkspaceModel,
  };
}
