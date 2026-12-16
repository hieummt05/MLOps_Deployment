import { useEffect, useState } from "react";
import { getUserHistory, type HistoryPage } from "../api";
import { EMOTIONS } from "@/types/domain";

export function useLogPage(project: number | undefined, scope: "monitoring" | "history",
                           classification = "all", source = "all", refresh?: unknown) {
  const filters = { project_id: project, scope, source,
    ...(EMOTIONS.some(e => e === classification)
      ? { emotion: classification } : { sentiment: classification }) };
  const filterKey = JSON.stringify(filters);
  const [size, setSize] = useState(50);
  const [position, move] = useState({filterKey, page: 1});
  useEffect(() => { move({filterKey, page: 1}); }, [filterKey]);
  const page = position.filterKey === filterKey ? position.page : 1;
  const key = JSON.stringify({...filters, page, page_size: size});
  const [result, setResult] = useState<{key: string; data?: HistoryPage}>();
  useEffect(() => {
    if (project === undefined) return;
    const abort = new AbortController();
    const params = JSON.parse(key);
    getUserHistory({params, signal: abort.signal}).then(({data}) => {
      if (abort.signal.aborted) return;
      if (Array.isArray(data)) {
        // Compatibility while the previous backend is still serving lists.
        const items = data.filter(r => (params.source === "all" || params.source === r.source)
          && (!params.emotion || params.emotion === (r.emotion_corrected ?? r.emotion))
          && (!params.sentiment || params.sentiment === "all" ||
              params.sentiment === (r.sentiment_corrected ?? r.sentiment)));
        data = {items, page: 1, page_size: size, total: items.length, total_pages: 1};
      }
      setResult({key, data});
    }).catch(() => { if (!abort.signal.aborted) setResult({key}); });
    return () => abort.abort();
  }, [key, project, refresh, size]);
  const data = result?.key === key ? result.data : undefined;
  const go = (page: number) => move({filterKey, page});
  return {filters, rows: data?.items ?? [], loading: result?.key !== key,
    pagination: {page, size, go, resize: (n: number) => { setSize(n); go(1); },
      failed: result?.key === key && !data, total: data?.total ?? 0, pages: data?.total_pages ?? 0}};
}
