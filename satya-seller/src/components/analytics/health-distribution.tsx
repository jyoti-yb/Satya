import React from "react";
import { cn } from "@/lib/utils";

interface DistributionBracket {
  range: string; // e.g. "90-100"
  count: number;
  percentage: number;
}

interface HealthDistributionProps {
  brackets: DistributionBracket[];
  className?: string;
}

export function HealthDistribution({ brackets, className }: HealthDistributionProps) {
  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center text-[10px] font-bold text-slate-400 uppercase tracking-wider">
        <span>Catalog Health Distribution</span>
        <span>Score brackets</span>
      </div>

      <div className="space-y-3">
        {brackets.map((item, idx) => (
          <div key={idx} className="space-y-1">
            <div className="flex justify-between items-center text-xs">
              <span className="font-semibold text-slate-700">{item.range} Score</span>
              <span className="font-mono text-slate-500">
                {item.count} items ({item.percentage}%)
              </span>
            </div>
            {/* Horizontal Bar */}
            <div className="w-full bg-slate-100 rounded-full h-2">
              <div
                className="bg-indigo-500 h-2 rounded-full transition-all duration-500"
                style={{ width: `${item.percentage}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
export default HealthDistribution;
