import { useEffect, useState } from "react";
import { AlertCircle, ExternalLink } from "lucide-react";
import type { DisplayRun } from "@/types/domain";
import { serviceLinks } from "@/lib/serviceLinks";

const intervalSeconds = 5 * 60;
const problems: Record<string, string> = {
  failed: "Release failed. Check the workflow and the current Production version before retrying.",
  failure: "Workflow failed. Check the run logs before retrying.",
  halted: "Release halted. An operator must verify the deployment before another change.",
  recovering: "Verification failed. Recovery is in progress. Do not retry.",
  cancelled: "Release cancelled. Check the current Production version.",
  timed_out: "Workflow timed out. Check the run logs before retrying.",
};

function QueueWarning({ time }: { time: string }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  const seconds = Math.max(0, Math.floor((now - Date.parse(time)) / 1000));
  const late = seconds >= intervalSeconds;
  return (
    <>
      <p className="font-bold" role="alert">
        {late ? "Release delayed: still queued after 5 minutes." : "Release queued: the workflow has not picked it up yet."}
      </p>
      <p>
        {Number.isFinite(seconds) && (
          <span className="tabular-nums">Waiting {Math.floor(seconds / 60)}m {seconds % 60}s. </span>
        )}
        {late
          ? "Ask an operator to check GitHub Actions and the GCP runner."
          : "GitHub Actions is scheduled every 5 minutes, but it can start later."}
        {" "}Do not submit the same change again.
      </p>
    </>
  );
}

export function ReleaseNotice({ runs }: { runs: DisplayRun[] }) {
  const run = runs.find(r => r.raw && "path" in r.raw && r.raw.path?.split("/").pop() === "basic_release.yml");
  if (!run) return null;
  const queued = run.status === "queued";
  const problem = problems[run.status];
  if (!queued && !problem) return null;
  return (
    <section aria-label="Release warning" className="mb-6 flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
      <AlertCircle aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />
      <div className="min-w-0 space-y-1 break-words">
        <p className="font-semibold">{run.details}</p>
        {queued ? <QueueWarning key={run.id} time={run.time} /> : <p role="alert">{problem}</p>}
        <a className="inline-flex items-center gap-1 font-bold underline" href={run.raw.html_url || serviceLinks.actions + "/workflows/basic_release.yml"} target="_blank" rel="noopener noreferrer">
          Reconcile model releases <ExternalLink aria-hidden className="h-4 w-4" />
        </a>
      </div>
    </section>
  );
}
