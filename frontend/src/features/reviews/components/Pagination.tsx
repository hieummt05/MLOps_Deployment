import type { useLogPage } from "../hooks/useLogPage";

export function Pagination({page, size, go, resize, failed, total, pages}:
    ReturnType<typeof useLogPage>["pagination"]) {
  if (failed) return <p role="alert">Could not load reviews.</p>;
  return <nav aria-label="Review pages" className="flex flex-wrap items-center gap-3 py-4 text-sm font-semibold">
    <select aria-label="Reviews per page" value={size} onChange={e => resize(Number(e.target.value))}>
      {[25,50,100].map(n => <option key={n} value={n}>{n} rows</option>)}
    </select>
    <span>Showing {total ? (page-1)*size+1 : 0}–{Math.min(page*size,total)} of {total} reviews</span>
    <button disabled={page <= 1} className="disabled:opacity-40" onClick={() => go(page-1)}>Previous</button>
    <span>{page} / {pages || 1}</span>
    <button disabled={page >= pages} className="disabled:opacity-40" onClick={() => go(page+1)}>Next</button>
  </nav>;
}
