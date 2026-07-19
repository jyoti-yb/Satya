import React from "react";
import { TrendingDown, Scale } from "lucide-react";
import { cn } from "@/lib/utils";

interface RiskMeterProps {
  score: number;
  benchmarkScore: number;
  label?: string;
  className?: string;
}

export function RiskMeter({
  score,
  benchmarkScore,
  label = "Return Risk Forecast",
  className,
}: RiskMeterProps) {
  const getRiskColor = (val: number) => {
    if (val < 15) return "text-green-600 bg-green-50";
    if (val < 30) return "text-amber-600 bg-amber-50";
    return "text-red-600 bg-red-50";
  };

  const getBarColor = (val: number) => {
    if (val < 15) return "bg-green-500";
    if (val < 30) return "bg-amber-500";
    return "bg-red-500";
  };

  return (
    <div className={cn("space-y-3", className)}>
      <div className="flex justify-between items-center text-xs font-semibold text-slate-500">
        <span>{label}</span>
        <span className={cn("text-[10px] font-bold rounded-sm px-1.5 py-0.5", getRiskColor(score))}>
          {score}% Risk
        </span>
      </div>

      {/* Progress Bar Container */}
      <div className="relative w-full bg-slate-200/80 rounded-full h-2">
        <div
          className={cn("h-2 rounded-full transition-all duration-500", getBarColor(score))}
          style={{ width: `${Math.min(score * 2.5, 100)}%` }}
        />
        {/* Benchmark Marker Indicator */}
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-slate-400 group"
          style={{ left: `${Math.min(benchmarkScore * 2.5, 98)}%` }}
          title={`Market Average: ${benchmarkScore}%`}
        >
          <span className="absolute -top-4 -translate-x-1/2 text-[8px] text-slate-400 font-bold whitespace-nowrap bg-white px-1 border border-slate-200 rounded-sm">
            Avg ({benchmarkScore}%)
          </span>
        </div>
      </div>

      <div className="text-[10px] text-slate-400 flex items-center gap-1">
        <TrendingDown className="w-3.5 h-3.5 text-indigo-500" />
        <span>Marketplace Average: {benchmarkScore}% return probability</span>
      </div>
    </div>
  );
}
