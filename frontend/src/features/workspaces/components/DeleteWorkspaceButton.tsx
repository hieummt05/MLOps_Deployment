"use client";

import type { HubController } from "@/features/hub/hooks/useHubController";
import { Trash2 } from "lucide-react";
export function DeleteWorkspaceButton({
  activeProject,
  handleDeleteProject,
}: Pick<HubController, "activeProject" | "handleDeleteProject">) {
  return (
    <div className="flex justify-center pt-16 border-t border-slate-100">
      <button
        onClick={() => handleDeleteProject(activeProject!.id)}
        className="flex items-center gap-2 text-rose-500 font-black text-xs uppercase tracking-[0.2em] hover:text-rose-600 transition-colors group"
      >
        <Trash2 className="w-4 h-4 group-hover:scale-110 transition-transform" />{" "}
        Delete Workspace
      </button>
    </div>
  );
}
