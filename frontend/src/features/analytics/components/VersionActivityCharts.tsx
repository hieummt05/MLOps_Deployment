"use client";
import { ChartViewport } from "@/features/analytics/components/ChartViewport";
import type { HubController } from "@/features/hub/hooks/useHubController";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function VersionActivityCharts({
  name,
  versionData,
  versionNegativeData,
  days,
  heatmapData,
}: Pick<
  HubController,
  "name" | "versionData" | "versionNegativeData" | "days" | "heatmapData"
>) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 print:grid-cols-2 print:gap-4">
      <div className="bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative group print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-slate-800 tracking-tight mb-2">
          Version Intelligence
        </h2>
        <div className="flex gap-4 mb-10">
          <span className="flex items-center gap-1.5 text-[11px] font-black text-teal-500 uppercase tracking-widest">
            <div className="w-1.5 h-1.5 bg-teal-500 rounded-full" /> Positivity
            %
          </span>
          <span className="flex items-center gap-1.5 text-[11px] font-black text-coral-500 uppercase tracking-widest">
            <div className="w-1.5 h-1.5 bg-coral-500 rounded-full" /> Negativity
            %
          </span>
        </div>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <BarChart
              data={versionData.map((v) => ({
                ...v,
                negative_rate:
                  versionNegativeData.find((nv) => nv.version === v.version)
                    ?.negative_rate || 0,
              }))}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#f1f5f9"
              />
              <XAxis
                dataKey="version"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <YAxis
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
                unit="%"
              />
              <Tooltip
                contentStyle={{ borderRadius: "1rem", border: "none" }}
              />
              <Bar
                dataKey="positive_rate"
                fill="#14b8a6"
                radius={[4, 4, 0, 0]}
                name="Positive %"
                barSize={12}
                animationDuration={1000}
              />
              <Bar
                dataKey="negative_rate"
                fill="#f43f5e"
                radius={[4, 4, 0, 0]}
                name="Negative %"
                barSize={12}
                animationDuration={1000}
              />
            </BarChart>
          </ChartViewport>
        </div>
      </div>

      <div className="bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative group print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-slate-800 tracking-tight mb-2">
          Hourly Engagement
        </h2>
        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-10">
          Stacked activity by day of week
        </p>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <BarChart
              data={Array.from({ length: 24 }, (_, i) => ({
                hour: `${i}h`,
                ...days.reduce(
                  (acc, day, di) => ({
                    ...acc,
                    [day]:
                      heatmapData.find((d) => d.hour === i && d.day === di)
                        ?.value || 0,
                  }),
                  {},
                ),
              }))}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#f1f5f9"
              />
              <XAxis
                dataKey="hour"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 9 }}
              />
              <YAxis
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 9 }}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: "1rem",
                  border: "none",
                  boxShadow: "0 10px 15px -3px rgb(0 0 0 / 0.1)",
                }}
              />
              <Legend
                iconType="circle"
                wrapperStyle={{
                  paddingTop: "10px",
                  fontSize: "8px",
                  fontWeight: "800",
                  textTransform: "uppercase",
                }}
              />
              {days.map((day, i) => (
                <Bar
                  key={day}
                  dataKey={day}
                  stackId="a"
                  fill={
                    [
                      "#6366f1",
                      "#8b5cf6",
                      "#a855f7",
                      "#d946ef",
                      "#ec4899",
                      "#f43f5e",
                      "#ef4444",
                    ][i]
                  }
                  animationDuration={1500}
                />
              ))}
            </BarChart>
          </ChartViewport>
        </div>
      </div>
    </div>
  );
}
