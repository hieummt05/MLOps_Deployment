"use client";
import {useEffect, useRef} from "react";
import type { HubActionContext } from "@/features/hub/types";
import * as reviewsApi from "@/features/reviews/api";
export function useReviewsActions({
  setPendingCorrections,
  setShowAuditModal,
  pendingCorrections,
  activeProject,
  auditBatchName,
  setSubmittingChanges,
  setAuditBatchName,
  fetchData,
}: Pick<
  HubActionContext,
  | "setPendingCorrections"
  | "setShowAuditModal"
  | "pendingCorrections"
  | "activeProject"
  | "auditBatchName"
  | "setSubmittingChanges"
  | "setAuditBatchName"
  | "fetchData"
>, epoch?: string) {
  const submitting = useRef<AbortController | null>(null);
  useEffect(() => {
    setSubmittingChanges(false);
    return () => submitting.current?.abort();
  }, [activeProject?.id, epoch, setSubmittingChanges]);
  const handleCorrection = (id: string, corrected: string) => {
    setPendingCorrections((prev) => ({ ...prev, [id]: corrected }));
  };

  const submitChanges = async () => {
    setShowAuditModal(true);
  };

  const submitAuditBatch = async () => {
    const ids = Object.keys(pendingCorrections);
    if (ids.length === 0 || !activeProject || !epoch || !auditBatchName) return;

    const controller = new AbortController();
    submitting.current = controller;
    const { signal } = controller;
    setSubmittingChanges(true);
    try {
      const token = localStorage.getItem("token");
      for (const id of ids) {
        await reviewsApi.correctEmotion({
          signal, params: {source_epoch: epoch, prediction_id: id, project_id: activeProject.id, corrected_sentiment: pendingCorrections[id]},
          headers: { Authorization: `Bearer ${token}` },
        });
      }
      await reviewsApi.postApiCorrectionSubmitAudit(ids, {
        signal, params: { source_epoch: epoch, dataset_name: auditBatchName, project_id: activeProject.id },
        headers: { Authorization: `Bearer ${token}` },
      });

      if (signal.aborted) return;
      setPendingCorrections({});
      setAuditBatchName("");
      setShowAuditModal(false);
      fetchData();
      alert(
        `Successfully consolidated ${ids.length} records into dataset: ${auditBatchName}`,
      );
    } catch (err) {
      if (!signal.aborted) alert("Failed to submit audit batch.");
    } finally {
      if (!signal.aborted) setSubmittingChanges(false);
    }
  };
  return { handleCorrection, submitChanges, submitAuditBatch };
}
