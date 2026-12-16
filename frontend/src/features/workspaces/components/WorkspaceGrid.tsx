"use client";

import {RenameProject} from "./RenameProject";
import type { HubController } from "@/features/hub/hooks/useHubController";
import { ArrowRight, FolderPlus, LayoutGrid, Plus } from "lucide-react";
export function WorkspaceGrid({
  name,
  setShowCreate,
  projects,setProjects,
  setActiveProject,
}: Pick<
  HubController,
  "name" | "setShowCreate" | "projects" | "setProjects" | "setActiveProject"
>) {
  return (
    <div>
      <div className="flex flex-wrap gap-3 justify-between items-center mb-10">
        <h2 className="text-2xl sm:text-4xl font-black text-slate-900 tracking-tight flex flex-wrap items-center gap-4">
          <LayoutGrid className="text-brand w-10 h-10" /> Workspaces
        </h2>
        <button
          onClick={() => setShowCreate(true)}
          className="bg-slate-900 text-white px-8 py-4 rounded-2xl font-black text-xs uppercase tracking-widest flex items-center gap-2 hover:bg-slate-800 transition-all shadow-xl shadow-slate-200"
        >
          <Plus className="w-5 h-5" /> New Workspace
        </button>
      </div>
      {/* Ultra-Compact Workspace Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {projects.map((p) => (
          <div
            key={p.id}
            onClick={() => setActiveProject(p)}
            className="group p-4 rounded-2xl border bg-white border-slate-100 shadow-sm hover:shadow-lg transition-all cursor-pointer relative overflow-hidden hover:scale-[1.05]"
          >
            <div className="w-10 h-10 rounded-lg flex items-center justify-center mb-3 bg-brand/5 text-brand group-hover:bg-brand group-hover:text-white transition-colors">
              <FolderPlus className="w-5 h-5" />
            </div>
            <h3 className="text-sm font-black text-slate-900 mb-0.5 truncate">
              {p.name}
            </h3>
            <RenameProject project={p} onRename={name=>setProjects(prev=>prev.map(x=>x.id===p.id?{...x,name}:x))}/>
            <p className="text-[11px] text-slate-400 font-bold uppercase mb-4">
              {p.monitor_strategy || "No Strategy"}
            </p>
            <div className="flex items-center justify-between pt-3 border-t border-slate-50">
              <div className="text-[11px] font-black text-slate-300 uppercase tracking-widest">
                {new Date(p.created_at || "").toLocaleDateString()}
              </div>
              <div className="text-brand opacity-0 group-hover:opacity-100 transition-opacity">
                <ArrowRight className="w-3 h-3" />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
