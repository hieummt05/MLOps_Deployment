"use client";
import type { AuditLog } from "@/types/domain";
import { useState } from "react";
export function useReviewsState() {
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [pendingCorrections, setPendingCorrections] = useState<
    Record<string, string>
  >({});
  const [submittingChanges, setSubmittingChanges] = useState(false);
  const [auditBatchName, setAuditBatchName] = useState("");
  const [showAuditModal, setShowAuditModal] = useState(false);
  return {
    auditLogs,
    setAuditLogs,
    pendingCorrections,
    setPendingCorrections,
    submittingChanges,
    setSubmittingChanges,
    auditBatchName,
    setAuditBatchName,
    showAuditModal,
    setShowAuditModal,
  };
}
