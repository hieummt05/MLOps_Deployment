"use client";
import { ChartViewport } from "@/features/analytics/components/ChartViewport";
import type { HubController } from "@/features/hub/hooks/useHubController";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function RatingCharts({
  monthlyData,
  ratingDist,
}: Pick<HubController, "monthlyData" | "ratingDist">) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 print:grid-cols-2 print:gap-4">
      <div className="bg-white p-5 sm:p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative overflow-hidden group print:shadow-none print:border-slate-100">
        <div className="flex flex-wrap gap-3 justify-between items-center mb-8">
          <h2 className="text-xl font-black text-slate-800 tracking-tight">
            Rating Trend
          </h2>
          <div className="flex gap-4">
            <span className="flex items-center gap-1.5 text-xs font-black text-amber-500 uppercase tracking-widest">
              <div className="w-1.5 h-1.5 bg-amber-500 rounded-full" /> Avg Star
              Rating
            </span>
          </div>
        </div>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <LineChart data={monthlyData}>
              <CartesianGrid
                strokeDasharray="5 5"
                vertical={false}
                stroke="#f1f5f9"
              />
              <XAxis
                dataKey="date"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <YAxis
                domain={[0, 5]}
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: "1rem",
                  border: "none",
                  boxShadow: "0 10px 15px -3px rgb(0 0 0 / 0.1)",
                }}
              />
              <Line
                type="monotone"
                dataKey="avg_rating"
                stroke="#f59e0b"
                strokeWidth={4}
                dot={{
                  r: 4,
                  fill: "#f59e0b",
                  strokeWidth: 2,
                  stroke: "#fff",
                }}
                animationDuration={1800}
              />
            </LineChart>
          </ChartViewport>
        </div>
      </div>
      <div className="bg-white p-5 sm:p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-slate-800 tracking-tight mb-2">
          Rating Distribution
        </h2>
        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-10">
          Spread of star ratings (1-5)
        </p>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <BarChart data={ratingDist}>
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#f1f5f9"
              />
              <XAxis
                dataKey="rating"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <YAxis
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <Tooltip
                cursor={{ fill: "#f8fafc" }}
                contentStyle={{ borderRadius: "1rem", border: "none" }}
              />
              <Bar
                dataKey="count"
                fill="#fbbf24"
                radius={[6, 6, 0, 0]}
                barSize={24}
                animationDuration={1500}
              />
            </BarChart>
          </ChartViewport>
        </div>
      </div>
    </div>
  );
}
