"use client";

import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function SpendChart({ data }: { data: { month: string; total: number }[] }) {
  return (
    <div className="h-56" aria-label="Approved spend by month">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 0, left: 0, bottom: 0 }}>
          <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#6f6e69" }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fontSize: 12, fill: "#6f6e69" }} axisLine={false} tickLine={false} width={56} />
          <Tooltip formatter={(value) => (typeof value === "number" ? value.toFixed(2) : String(value))} />
          <Bar dataKey="total" fill="#1f7a56" radius={[2, 2, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
