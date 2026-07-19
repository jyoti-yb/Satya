import React from "react";
import { Scale } from "lucide-react";
import { cn } from "@/lib/utils";

interface ComparisonItem {
  attribute: string;
  myValue: string | number;
  categoryAverage: string | number;
  deviation: string; // e.g. "+1.2 inch" or "-0.5 inch"
  status: "optimal" | "drift";
}

interface NeighborComparisonProps {
  category: string;
  comparisons: ComparisonItem[];
  className?: string;
}

export function NeighborComparison({
  category,
  comparisons,
  className,
}: NeighborComparisonProps) {
  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
        <div className="flex items-center gap-1.5">
          <Scale className="w-4 h-4 text-indigo-500" />
          <span>Category Baseline Check</span>
        </div>
        <span className="text-[10px] text-slate-400 font-medium">Div: {category}</span>
      </div>

      <div className="space-y-2">
        {comparisons.map((item, idx) => (
          <div key={idx} className="p-3 border border-slate-100 bg-slate-50/50 rounded-lg flex items-center justify-between text-xs gap-3">
            <div>
              <p className="font-semibold text-slate-700">{item.attribute}</p>
              <p className="text-[10px] text-slate-400">
                Category Average: {item.categoryAverage}
              </p>
            </div>
            <div className="text-right">
              <span className="text-[9px] text-slate-400 block font-semibold">Deviation</span>
              <span
                className={cn(
                  "font-extrabold",
                  item.status === "optimal" ? "text-green-600" : "text-red-600"
                )}
              >
                {item.myValue} ({item.deviation})
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
export default NeighborComparison;
