"use client";

import { useEffect, useRef, useState } from "react";
import type { UploadPreview } from "@/types/domain";
import { apiErrorMessage } from "@/lib/api/client";
import { listWorkspaceBatches, previewTraining, previewWorkspace } from "@/features/model-management/api";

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
  const [batches, setBatches] = useState<{name: string; count: number}[] | null>(null);
  const [batch, setBatch] = useState("");
  const reviewed = batches?.find(b => b.name === batch)?.count ?? 0;
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => {
    if (!project) return;
    const controller = new AbortController();
    listWorkspaceBatches(project, controller.signal).then(({data}) => {
      if (!controller.signal.aborted) setBatches(data);
    }).catch(err => {
      if (!controller.signal.aborted) setError(apiErrorMessage(err, "Could not load reviewed batches."));
    });
    return () => controller.abort();
  }, [project]);
  useEffect(() => {
    if (!preview) return;
    const id = setTimeout(() => {
      onChange(null);
      setError("Preview expired. Validate your data again.");
    }, Math.max(0, preview.expires * 1000 - Date.now()));
    return () => clearTimeout(id);
  }, [preview, onChange]);

  async function validate(file?: File) {
    onChange(null);
    setError("");
    if (file && file.size > 1048576) return setError("Maximum CSV size: 1 MiB.");
    const controller = new AbortController();
    request.current = controller;
    setChecking(true);
    try {
      const form = new FormData();
      if (file) form.set("file", file);
      const { data } = project
        ? await previewWorkspace(project, batch, tier, controller.signal)
        : await previewTraining(form, {params: { project_id: 0, tier }, signal: controller.signal});
      if (!controller.signal.aborted) onChange(data);
    } catch (e) {
      if (!controller.signal.aborted) setError(apiErrorMessage(e, "Validation failed. Try again."));
    } finally {
      if (!controller.signal.aborted) setChecking(false);
    }
  }

  return (
    <section className="mt-3 space-y-3 text-sm text-slate-600">
      {project ? (
        <>
          {batches === null && !error && <p role="status">Looking for reviewed datasets…</p>}
          {batches?.length === 0 && (
            <p>No reviewed datasets yet. In Monitoring, confirm each emotion, then choose Submit Reviews → New dataset.</p>
          )}
          {batches && batches.length > 0 && (
            <>
              <label className="block text-xs font-bold text-slate-700">Audited dataset
                <select value={batch} disabled={checking || disabled}
                  onChange={e => {setBatch(e.target.value); onChange(null); setError("");}}
                  className="mt-2 block w-full min-w-0 rounded-xl border border-slate-200 bg-white p-3">
                  <option value="">Choose a batch…</option>
                  {batches.map(b => <option key={b.name} value={b.name}>{b.name} · {b.count} reviewed</option>)}
                </select>
              </label>
              <p className="text-xs">Up to 250 per batch · 512 characters per review. Unconfirmed predictions are excluded.</p>
              {batch && <p role="status" className="text-xs font-bold">
                {reviewed} reviewed · {reviewed < 100 ? (100 - reviewed) + " more needed before preview"
                  : reviewed > 250 ? "Choose a smaller batch" : "Preview to check eligibility"}
              </p>}
              <button type="button" disabled={!batch || reviewed < 100 || reviewed > 250 || checking || disabled} onClick={() => validate()}
                className="rounded-xl border border-emerald-300 bg-white px-4 py-2 text-xs font-bold text-emerald-800 disabled:opacity-50">
                Preview batch
              </button>
            </>
          )}
        </>
      ) : (
        <>
      <p>Use UTF-8 CSV with exactly two columns: <code>text,emotion</code>. One reviewed label per row.</p>
      <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-2">
        <code className="block">text,emotion<br />&quot;Great update, thanks!&quot;,joy</code>
        <p>{labels.join(" · ")}</p>
        <p>Up to 250 rows · 512 characters per review · 1 MiB. Do not include personal data.</p>
        <a download="training_template.csv" className="inline-block font-bold text-emerald-700 underline"
           href={"data:text/csv;charset=utf-8," + encodeURIComponent(template)}>Download CSV template</a>
      </div>
      <input type="file" accept=".csv" aria-label="Upload training CSV"
        className="block w-full min-w-0 text-xs file:mr-2 file:rounded-lg file:border-0 file:bg-slate-900 file:p-3 file:font-bold file:text-white"
        disabled={checking || disabled}
        onChange={e => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void validate(file);
        }} />
        </>
      )}
      {checking && <p role="status">Checking labels, duplicates and {tier.toUpperCase()} features…</p>}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {preview && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs space-y-2" role="status">
          <strong className="text-emerald-900">{preview.accepted} of {preview.total} accepted · {(50000 + preview.accepted).toLocaleString("en-US")} training rows</strong>
          <p>{preview.duplicates} repeated in {project ? 'batch' : 'file'} · {preview.excluded} already in protected data</p>
          <div className="grid grid-cols-2 gap-1">
            {labels.map(label => <span key={label}>{label}: <b>{preview.counts[label]}</b></span>)}
          </div>
          {Math.max(...Object.values(preview.counts)) > preview.accepted / 2 &&
            <p className="text-amber-800">One label accounts for over half the batch. Check class balance.</p>}
          <p className="break-all">SHA-256: {preview.file_sha}</p>
          <p>Valid until {new Date(preview.expires * 1000).toLocaleTimeString()}. Training creates a version for review, not a production deployment.</p>
        </div>
      )}
    </section>
  );
}
