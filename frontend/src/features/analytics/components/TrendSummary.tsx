"use client";
import { ChartViewport } from "@/features/analytics/components/ChartViewport";
import type { HubController } from "@/features/hub/hooks/useHubController";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function TrendSummary({
  monthlyData,
  sentimentData,
}: Pick<HubController, "monthlyData" | "sentimentData">) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 print:grid-cols-2 print:gap-4">
      <div className="lg:col-span-2 bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative overflow-hidden group print:shadow-none print:border-slate-100">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-xl font-black text-slate-800 tracking-tight">
            Intelligence Trends
          </h2>
          <div className="flex gap-4">
            <span className="flex items-center gap-1.5 text-xs font-black text-teal-500 uppercase tracking-widest">
              <div className="w-2 h-2 bg-teal-500 rounded-full" /> Positive
            </span>
            <span className="flex items-center gap-1.5 text-xs font-black text-coral-500 uppercase tracking-widest">
              <div className="w-2 h-2 bg-coral-500 rounded-full" /> Negative
            </span>
          </div>
        </div>
        <div className="h-[350px] w-full print:h-[250px]">
          <ChartViewport width="100%" height="100%">
            <AreaChart data={monthlyData}>
              <defs>
                <linearGradient id="colorPos" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#14b8a6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#14b8a6" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorNeg" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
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
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#94a3b8", fontSize: 10, fontWeight: 700 }}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: "1.5rem",
                  border: "none",
                  padding: "1rem",
                  boxShadow: "0 20px 25px -5px rgb(0 0 0 / 0.1)",
                }}
              />
              <Area
                type="monotone"
                dataKey="positive"
                stroke="#14b8a6"
                strokeWidth={4}
                fillOpacity={1}
                fill="url(#colorPos)"
                animationDuration={1200}
              />
              <Area
                type="monotone"
                dataKey="negative"
                stroke="#f43f5e"
                strokeWidth={4}
                fillOpacity={1}
                fill="url(#colorNeg)"
                animationDuration={1200}
              />
            </AreaChart>
          </ChartViewport>
        </div>
      </div>
      <div className="bg-white p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 flex flex-col items-center justify-center print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-slate-800 tracking-tight mb-10 w-full text-left">
          Sentiment Split
        </h2>
        <div className="flex-1 h-[280px] w-full relative print:h-[200px]">
          <ChartViewport width="100%" height="100%">
            <PieChart>
              <Pie
                data={sentimentData}
                cx="50%"
                cy="50%"
                innerRadius={80}
                outerRadius={105}
                paddingAngle={8}
                dataKey="value"
                stroke="none"
              >
                {sentimentData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={["#14b8a6", "#f43f5e", "#6366f1"][index % 3]}
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ borderRadius: "1rem", border: "none" }}
              />
            </PieChart>
          </ChartViewport>
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <p className="text-xs font-black text-slate-400 uppercase tracking-widest mb-1">
              Total Analyzed
            </p>
            <p className="text-4xl font-black text-slate-900 tracking-tighter tabular-nums print:text-2xl">
              {sentimentData
                .reduce((acc, curr) => acc + curr.value, 0)
                .toLocaleString()}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
