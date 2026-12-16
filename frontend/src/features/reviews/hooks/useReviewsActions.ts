"use client";
import {useEffect, useRef} from "react";
import type { HubActionContext } from "@/features/hub/types";
import { apiErrorMessage } from "@/lib/api/client";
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
  const hashes = useRef<Record<string, string | undefined>>({});
  const submitting = useRef<AbortController | null>(null);
  useEffect(() => {
    hashes.current = {};
    setSubmittingChanges(false);
    return () => submitting.current?.abort();
  }, [activeProject?.id, epoch, setSubmittingChanges]);
  const handleCorrection = (id: string, corrected: string, hash?: string | null) => {
    hashes.current[id] = hash ?? undefined;
    setPendingCorrections(prev => {
      const next = {...prev};
      if (corrected) next[id] = corrected;
      else delete next[id];
      return next;
    });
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
          signal, params: {review_sha: hashes.current[id], source_epoch: epoch, prediction_id: id, project_id: activeProject.id, corrected_sentiment: pendingCorrections[id]},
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
      if (!signal.aborted) alert(apiErrorMessage(err, "Failed to submit audit batch."));
    } finally {
      if (!signal.aborted) setSubmittingChanges(false);
    }
  };
  return { handleCorrection, submitChanges, submitAuditBatch };
}
