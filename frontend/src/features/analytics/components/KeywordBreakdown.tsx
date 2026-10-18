"use client";
import { ChartViewport } from "@/features/analytics/components/ChartViewport";
import type { HubController } from "@/features/hub/hooks/useHubController";
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from "recharts";

export function KeywordBreakdown({
  topPositiveIssues,
  topIssues,
}: Pick<HubController, "topPositiveIssues" | "topIssues">) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 print:grid-cols-2 print:gap-4">
      <div className="bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative group print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-teal-600 tracking-tight mb-2">
          Top Positive Keywords
        </h2>
        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-10">
          Common praises from users
        </p>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <BarChart
              layout="vertical"
              data={topPositiveIssues}
              margin={{ left: 40 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                horizontal={false}
                stroke="#f1f5f9"
              />
              <XAxis type="number" hide />
              <YAxis
                dataKey="word"
                type="category"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#0d9488", fontSize: 11, fontWeight: 800 }}
              />
              <Tooltip
                contentStyle={{ borderRadius: "1rem", border: "none" }}
              />
              <Bar
                dataKey="count"
                fill="#14b8a6"
                radius={[0, 6, 6, 0]}
                barSize={16}
                animationDuration={2000}
              />
            </BarChart>
          </ChartViewport>
        </div>
      </div>

      <div className="bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative group print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-coral-600 tracking-tight mb-2">
          Top Negative Keywords
        </h2>
        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-10">
          AI-identified common complaints
        </p>
        <div className="h-[300px] w-full print:h-[220px]">
          <ChartViewport width="100%" height="100%">
            <BarChart layout="vertical" data={topIssues} margin={{ left: 40 }}>
              <CartesianGrid
                strokeDasharray="3 3"
                horizontal={false}
                stroke="#f1f5f9"
              />
              <XAxis type="number" hide />
              <YAxis
                dataKey="word"
                type="category"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#e11d48", fontSize: 11, fontWeight: 800 }}
              />
              <Tooltip
                contentStyle={{ borderRadius: "1rem", border: "none" }}
              />
              <Bar
                dataKey="count"
                fill="#f43f5e"
                radius={[0, 6, 6, 0]}
                barSize={16}
                animationDuration={2000}
              />
            </BarChart>
          </ChartViewport>
        </div>
      </div>
    </div>
  );
}
