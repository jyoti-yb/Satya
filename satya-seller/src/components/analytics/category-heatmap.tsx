import React from "react";
import { cn } from "@/lib/utils";

interface HeatmapCell {
  category: string;
  metricLabel: string;
  value: number; // e.g. from 0 to 100 representing discrepancy density
}

interface CategoryHeatmapProps {
  cells: HeatmapCell[];
  className?: string;
}

export function CategoryHeatmap({ cells, className }: CategoryHeatmapProps) {
  const getCellColor = (val: number) => {
    // Return background shade of pink/magenta depending on discrepancy level
    if (val < 20) return "bg-green-50/50 text-green-800 border-green-100";
    if (val < 45) return "bg-amber-50/50 text-amber-800 border-amber-100";
    if (val < 70) return "bg-pink-50 text-primary border-pink-100";
    return "bg-pink-100 text-pink-900 border-pink-200 font-extrabold";
  };

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center text-[10px] font-bold text-slate-400 uppercase tracking-wider">
        <span>Category discrepancy index</span>
        <span>Audit Density</span>
      </div>

      <div className="grid gap-2 sm:grid-cols-2 md:grid-cols-3">
        {cells.map((cell, idx) => (
          <div
            key={idx}
            className={cn(
              "p-3 rounded-lg border text-xs flex justify-between items-center transition-all",
              getCellColor(cell.value)
            )}
          >
            <div>
              <p className="font-semibold truncate max-w-[120px]">{cell.category}</p>
              <p className="text-[9px] opacity-70 mt-0.5">{cell.metricLabel}</p>
            </div>
            <span className="text-xs font-mono font-extrabold">{cell.value}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}
export default CategoryHeatmap;
