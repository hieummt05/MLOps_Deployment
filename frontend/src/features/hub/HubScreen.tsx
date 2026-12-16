"use client";

import { Loader2 } from "lucide-react";

import { AuditBatchModal } from "./components/AuditBatchModal";
import { CreateWorkspaceModal } from "./components/CreateWorkspaceModal";
import { GlobalHubView } from "./components/GlobalHubView";
import { HarvestModal } from "./components/HarvestModal";
import { WorkspaceHubView } from "./components/WorkspaceHubView";
import { useHubController } from "./hooks/useHubController";
export default function HubScreen() {
  const hub = useHubController();
  const {
    loading,
    projects,
    activeProject,
    showCreate,
    showHarvestModal,
    showAuditModal,
  } = hub;
  if (loading && !projects.length)
    return (
      <div className="flex flex-col items-center justify-center h-[80vh]">
        <Loader2 className="w-12 h-12 text-brand animate-spin mb-4" />
        <p className="text-gray-500 font-medium italic">
          Synchronizing neural hub...
        </p>
      </div>
    );
  return (
    <div className="animate-in fade-in duration-700 pb-20 max-w-7xl mx-auto px-4">
      <style jsx global>{`
        @media print {
          @page {
            size: A4;
            margin: 1cm;
          }
          body {
            background: white !important;
          }
          .print-break-inside-avoid {
            break-inside: avoid;
          }
          .animate-in {
            animation: none !important;
          }
        }
      `}</style>
      <div className="mb-12 flex justify-between items-end print:hidden">
        <div>
          <h1 className="text-5xl font-black text-slate-900 tracking-tight mb-2">
            {activeProject ? activeProject.name : "Universal Hub"}
          </h1>
          <p className="text-slate-500 text-lg font-medium">
            {activeProject
              ? `Project-specific intelligence & correction.`
              : "Global sentiment toolkit."}
          </p>
        </div>
      </div>

      {!activeProject ? (
        <GlobalHubView {...hub} />
      ) : (
        <WorkspaceHubView {...hub} />
      )}

      {showCreate && <CreateWorkspaceModal {...hub} />}

      {/* NEW: Harvest Options Modal */}
      {showHarvestModal && <HarvestModal {...hub} />}

      {/* NEW: Audit Batch Modal */}
      {showAuditModal && <AuditBatchModal key={activeProject?.id} {...hub} />}
    </div>
  );
}
