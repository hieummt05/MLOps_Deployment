"use client";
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
>) {
  const handleCorrection = (id: string, corrected: string) => {
    setPendingCorrections((prev) => ({ ...prev, [id]: corrected }));
  };

  const submitChanges = async () => {
    setShowAuditModal(true);
  };

  const submitAuditBatch = async () => {
    const ids = Object.keys(pendingCorrections);
    if (ids.length === 0 || !activeProject || !auditBatchName) return;

    setSubmittingChanges(true);
    try {
      const token = localStorage.getItem("token");
      for (const id of ids) {
        await reviewsApi.correctEmotion({
          params: {prediction_id: id, project_id: activeProject.id, corrected_sentiment: pendingCorrections[id]},
          headers: { Authorization: `Bearer ${token}` },
        });
      }
      await reviewsApi.postApiCorrectionSubmitAudit(ids, {
        params: { dataset_name: auditBatchName, project_id: activeProject.id },
        headers: { Authorization: `Bearer ${token}` },
      });

      setPendingCorrections({});
      setAuditBatchName("");
      setShowAuditModal(false);
      fetchData();
      alert(
        `Successfully consolidated ${ids.length} records into dataset: ${auditBatchName}`,
      );
    } catch (err) {
      alert("Failed to submit audit batch.");
    } finally {
      setSubmittingChanges(false);
    }
  };
  return { handleCorrection, submitChanges, submitAuditBatch };
}
