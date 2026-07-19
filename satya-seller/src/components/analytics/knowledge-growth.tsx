import React from "react";
import { BrainCircuit } from "lucide-react";
import { cn } from "@/lib/utils";

interface GrowthMonth {
  month: string;
  rulesCount: number;
}

interface KnowledgeGrowthProps {
  growthData: GrowthMonth[];
  className?: string;
}

export function KnowledgeGrowth({ growthData, className }: KnowledgeGrowthProps) {
  const counts = growthData.map((d) => d.rulesCount);
  const max = Math.max(...counts, 10);

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
        <div className="flex items-center gap-1.5">
          <BrainCircuit className="w-4 h-4 text-indigo-600 animate-pulse" />
          <span>Knowledge Base Growth</span>
        </div>
        <span className="text-[10px] text-slate-400 font-medium">Accumulated vectors</span>
      </div>

      {/* Vertical bars grid display */}
      <div className="flex items-end justify-between h-24 pt-4 px-2">
        {growthData.map((data, idx) => {
          const barHeight = max > 0 ? (data.rulesCount / max) * 100 : 0;
          return (
            <div key={idx} className="flex flex-col items-center gap-2 group cursor-pointer">
              {/* Tooltip bar score */}
              <span className="text-[8px] font-mono text-indigo-600 opacity-0 group-hover:opacity-100 transition-opacity font-bold">
                {data.rulesCount}
              </span>
              {/* Vertical Bar */}
              <div className="w-6 bg-slate-100 rounded-t-sm relative h-16 flex items-end">
                <div
                  className="bg-indigo-500 rounded-t-sm w-full transition-all duration-500 hover:bg-indigo-600"
                  style={{ height: `${barHeight}%` }}
                />
              </div>
              <span className="text-[8px] font-semibold text-slate-400">{data.month}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
export default KnowledgeGrowth;
