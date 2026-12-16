'use client';
import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';

import type { Project } from '@/types/domain';

import { useAuth } from './AuthContext';
import { getApiProjectsById } from '@/features/workspaces/api';

function summary(p:Project):Project {
  const {id,name,description,monitor_strategy,apply_mode,model_key} = p;
  return {id,name,description,monitor_strategy,apply_mode,model_key};
}

interface ProjectContextType {
  activeProject: Project | null;
  setActiveProject: (project: Project | null) => void;
}

const ProjectContext = createContext<ProjectContextType | undefined>(undefined);

export function ProjectProvider({ children }: { children: React.ReactNode }) {
  const [activeProject, setActiveProjectState] = useState<Project | null>(null);

  const {user,loading} = useAuth();
  const [ready,setReady]=useState(false);
  const setActiveProject = useCallback((project: Project | null) => {
    setActiveProjectState(project ? summary(project) : null);
    if (project) localStorage.setItem('activeProjectId', String(project.id));
    else localStorage.removeItem('activeProjectId');
  }, []);

  useEffect(() => {
    if (loading) return;
    let id = Number(localStorage.activeProjectId);
    try {
      if (!id) id = JSON.parse(localStorage.activeProject || "null")?.id;
    } catch { /* Discard malformed legacy storage. */ }
    localStorage.removeItem('activeProject');
    if (!user || !Number.isSafeInteger(id) || id < 1) {
      setActiveProject(null);
      setReady(true);
      return;
    }
    const controller = new AbortController();
    getApiProjectsById(id, {signal:controller.signal}).then(({data})=>{
      if (!controller.signal.aborted) setActiveProject(data.id===id ? data : null);
    }).catch(()=>{
      if (!controller.signal.aborted) setActiveProject(null);
    }).finally(()=>{ if (!controller.signal.aborted) setReady(true) });
    return () => controller.abort();
  },[user,loading,setActiveProject]);

  if (!ready || loading) return null;
  return (
    <ProjectContext.Provider value={{ activeProject, setActiveProject }}>
      {children}
    </ProjectContext.Provider>
  );
}

export function useProject() {
  const context = useContext(ProjectContext);
  if (context === undefined) {
    throw new Error('useProject must be used within a ProjectProvider');
  }
  return context;
}
