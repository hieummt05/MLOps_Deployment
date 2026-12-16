"use client";

import { useEffect, useRef, useState } from "react";
import type { UploadPreview } from "@/types/domain";
import { apiErrorMessage } from "@/lib/api/client";
import { previewTraining } from "@/features/model-management/api";

const labels = ["joy","sadness","fear","anger","disgust","surprise","contempt","no_emotion"];
const template = "text,emotion\r\n";

type Props = {
  project?: number;
  tier: string;
  preview: UploadPreview | null;
  onChange: (batch: UploadPreview | null) => void;
  disabled: boolean;
};

export function TrainingUpload({ project, tier, preview, onChange, disabled }: Props) {
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => {
    if (!preview) return;
    const id = setTimeout(() => {
      onChange(null);
      setError("Preview expired. Select the CSV again.");
    }, Math.max(0, preview.expires * 1000 - Date.now()));
    return () => clearTimeout(id);
  }, [preview, onChange]);

  async function validate(file: File) {
    onChange(null);
    setError("");
    if (file.size > 1048576) return setError("Maximum CSV size: 1 MiB.");
    const controller = new AbortController();
    request.current = controller;
    setChecking(true);
    try {
      const form = new FormData();
      form.set("file", file);
      const { data } = await previewTraining(form, {
        params: { project_id: project, tier }, signal: controller.signal,
      });
      if (!controller.signal.aborted) onChange(data);
    } catch (e) {
      if (!controller.signal.aborted) setError(apiErrorMessage(e, "Validation failed. Try again."));
    } finally {
      if (!controller.signal.aborted) setChecking(false);
    }
  }

  return (
    <section className="mt-3 space-y-3 text-sm text-slate-600">
      <p>Use UTF-8 CSV with exactly two columns: <code>text,emotion</code>. One reviewed label per row.</p>
      <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-2">
        <code className="block">text,emotion<br />&quot;Great update, thanks!&quot;,joy</code>
        <p>{labels.join(" · ")}</p>
        <p>Up to 250 rows · 512 characters per review · 1 MiB. Do not include personal data.</p>
        <a download="training_template.csv" className="inline-block font-bold text-emerald-700 underline"
           href={"data:text/csv;charset=utf-8," + encodeURIComponent(template)}>Download CSV template</a>
      </div>
      {!project && <p>Select a workspace before uploading.</p>}
      <input type="file" accept=".csv" aria-label="Upload training CSV"
        className="block w-full min-w-0 text-xs file:mr-2 file:rounded-lg file:border-0 file:bg-slate-900 file:p-3 file:font-bold file:text-white"
        disabled={!project || checking || disabled}
        onChange={e => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void validate(file);
        }} />
      {checking && <p role="status">Checking labels, duplicates and {tier.toUpperCase()} features…</p>}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {preview && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs space-y-2" role="status">
          <strong className="text-emerald-900">{preview.accepted} of {preview.total} accepted · {(50000 + preview.accepted).toLocaleString("en-US")} training rows</strong>
          <p>{preview.duplicates} repeated in file · {preview.excluded} already in protected data</p>
          <div className="grid grid-cols-2 gap-1">
            {labels.map(label => <span key={label}>{label}: <b>{preview.counts[label]}</b></span>)}
          </div>
          {Math.max(...Object.values(preview.counts)) > preview.accepted / 2 &&
            <p className="text-amber-800">One label accounts for over half the upload. Check class balance.</p>}
          <p className="break-all">SHA-256: {preview.file_sha}</p>
          <p>Valid until {new Date(preview.expires * 1000).toLocaleTimeString()}. Training creates a version for review, not a production deployment.</p>
        </div>
      )}
    </section>
  );
}
