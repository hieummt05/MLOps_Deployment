import { act, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ReleaseNotice } from "./ReleaseNotice";
import type { DisplayRun } from "@/types/domain";

function event(status: string, id = "current"): DisplayRun {
  const time = new Date(Date.now() - 299000).toISOString();
  const name = "BASIC v1 → v7";
  const raw = { id, status, name, path: "basic_release.yml", created_at: time, html_url: "" };
  return { id, status, time, details: name, type: "GitHub", raw };
}

afterEach(() => { vi.useRealTimers(); });

it("warns immediately on reload and escalates at 5 minutes without reporting a failed release", () => {
  vi.useFakeTimers();
  const { rerender } = render(<ReleaseNotice runs={[event("queued")]} />);
  expect(screen.getByRole("alert")).toHaveTextContent("Release queued");
  expect(screen.getByText(/Waiting 4m 59s/)).toBeVisible();
  expect(screen.getByRole("link")).toHaveAttribute("href", expect.stringContaining("workflows/basic_release.yml"));
  act(() => { vi.advanceTimersByTime(1000); });
  expect(screen.getByRole("alert")).toHaveTextContent("Release delayed");
  expect(screen.queryByText(/failed/i)).toBeNull();
  rerender(<ReleaseNotice runs={[event("building")]} />);
  expect(screen.queryByRole("alert")).toBeNull();
});

it.each(["failed", "recovering", "halted", "timed_out"])("shows %s before five minutes", status => {
  render(<ReleaseNotice runs={[event(status)]} />);
  expect(screen.getByRole("alert")).toBeVisible();
});

it("ignores obsolete failures and other workflows", () => {
  const ci = event("queued", "ci");
  if ("path" in ci.raw) ci.raw.path = "ci.yml";
  render(<ReleaseNotice runs={[ci, event("success"), event("failed", "previous")]} />);
  expect(screen.queryByRole("alert")).toBeNull();
});
