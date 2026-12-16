"use client";
import { EMOTIONS, emotionName, emotionColor } from "@/types/domain";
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
      <div className="lg:col-span-2 bg-white p-5 sm:p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 relative overflow-hidden group print:shadow-none print:border-slate-100">
        <div className="flex flex-wrap gap-3 justify-between items-center mb-8">
          <h2 className="text-xl font-black text-slate-800 tracking-tight">
            Intelligence Trends
          </h2>
          <div className="flex flex-wrap gap-2 text-xs font-semibold capitalize">
              {sentimentData.map(item => <span key={item.name} style={{color:item.color}}>{item.name}</span>)}
            </div>
        </div>
        <div className="h-[350px] w-full print:h-[250px]">
          <ChartViewport width="100%" height="100%">
            <AreaChart data={monthlyData}>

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
              {EMOTIONS.map(label => (
                <Area key={label} name={emotionName(label)} dataKey={label} stackId="emotions"
                  stroke={emotionColor[label]} fill={emotionColor[label]} fillOpacity={0.55} />
              ))}
            </AreaChart>
          </ChartViewport>
        </div>
      </div>
      <div className="bg-white p-5 sm:p-8 rounded-5xl shadow-xl shadow-slate-200/40 border border-slate-50 flex flex-col items-center justify-center print:shadow-none print:border-slate-100">
        <h2 className="text-xl font-black text-slate-800 tracking-tight mb-10 w-full text-left">
          Emotion Split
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
                    fill={entry.color}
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
              Single-label
            </p>
            <p className="text-2xl sm:text-4xl font-black text-slate-900 tracking-tighter tabular-nums print:text-2xl">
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
