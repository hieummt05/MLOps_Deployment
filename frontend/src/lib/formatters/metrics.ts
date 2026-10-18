export const NO_METRIC = "Chưa có dữ liệu";

export function formatPercent(value: number | null | undefined): string {
  return typeof value === "number" && Number.isFinite(value)
    ? `${(value > 1 ? value : value * 100).toFixed(1)}%`
    : NO_METRIC;
}

export function formatLatency(value: number | null | undefined): string {
  return typeof value === "number" && Number.isFinite(value)
    ? `${value}ms`
    : NO_METRIC;
}
