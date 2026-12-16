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
  setSubmittingChanges,
  setAuditBatchName,
  fetchData,
}: Pick<
  HubActionContext,
  | "setPendingCorrections"
  | "setShowAuditModal"
  | "pendingCorrections"
  | "activeProject"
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

  const submitAuditBatch = async (mode: "create" | "append", dataset: string) => {
    const ids = Object.keys(pendingCorrections);
    if (ids.length === 0 || !activeProject || !epoch || !dataset || submitting.current?.signal.aborted === false) return;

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
      const {data} = await reviewsApi.postApiCorrectionSubmitAudit(ids, {
        signal, params: { source_epoch: epoch, mode, dataset_name: dataset, project_id: activeProject.id },
        headers: { Authorization: `Bearer ${token}` },
      });

      if (signal.aborted) return;
      setPendingCorrections({});
      setAuditBatchName("");
      setShowAuditModal(false);
      fetchData();
      alert(
        `${dataset}: ${data.count} added, ${data.skipped} duplicates skipped. ${data.total} reviews saved.`,
      );
    } catch (err) {
      if (!signal.aborted) alert(apiErrorMessage(err, "Failed to submit audit batch."));
    } finally {
      if (submitting.current === controller) submitting.current = null;
      if (!signal.aborted) setSubmittingChanges(false);
    }
  };
  return { handleCorrection, submitChanges, submitAuditBatch };
}
