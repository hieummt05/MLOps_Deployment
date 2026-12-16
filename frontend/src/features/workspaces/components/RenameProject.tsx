import {useEffect, useRef} from "react";
import client, { apiErrorMessage } from "@/lib/api/client";
import { useProject } from "@/context/ProjectContext";
import type { Project } from "@/types/domain";
export function RenameProject({project,onRename}:{project:Project;onRename:(name:string)=>void}) {
  const {activeProject,setActiveProject}=useProject();
  const alive = useRef(false);
  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; };
  }, [project.id]);
  return <button type="button" className="text-xs font-semibold text-emerald-700 hover:underline"
    onClick={async e=>{
      e.stopPropagation();
      const name=window.prompt("Rename workspace",project.name)?.trim();
      if (!name || name===project.name) return;
      try {
        const r=await client.patch<{name:string}>(`/api/projects/${project.id}`,null,{
          params:{name},headers:{Authorization:"Bearer "+localStorage.getItem("token")}});
        if (!alive.current) return;
        if(activeProject?.id===project.id) setActiveProject({...activeProject,name:r.data.name});
        onRename(r.data.name);
      } catch(err){window.alert(apiErrorMessage(err,"Unable to rename workspace"))}
    }}>Rename</button>
}
