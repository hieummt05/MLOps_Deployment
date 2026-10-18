import { ResponsiveContainer } from "recharts";
import type { ComponentProps } from "react";

/** Shared responsive chart frame; it adds no DOM around the original chart. */
export function ChartViewport(
  props: ComponentProps<typeof ResponsiveContainer>,
) {
  return <ResponsiveContainer {...props} />;
}
