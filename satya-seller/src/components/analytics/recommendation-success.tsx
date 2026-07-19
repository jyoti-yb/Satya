import React from "react";
import { Sparkles, CheckCircle2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface RecommendationSuccessProps {
  appliedCount: number;
  dismissedCount: number;
  reductionPercentage: number; // e.g. 18.4 representing 18.4% fewer returns
  className?: string;
}

export function RecommendationSuccess({
  appliedCount,
  dismissedCount,
  reductionPercentage,
  className,
}: RecommendationSuccessProps) {
  const total = appliedCount + dismissedCount;
  const acceptanceRate = total > 0 ? Math.round((appliedCount / total) * 100) : 0;

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-4", className)}>
      <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
        <CheckCircle2 className="w-4 h-4 text-green-500" />
        <span>Optimisation Feedback Metrics</span>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <div className="p-2.5 border border-slate-100 bg-slate-50/50 rounded-lg text-center">
          <span className="text-[8px] text-slate-400 block font-semibold uppercase">Applied</span>
          <p className="text-sm font-extrabold text-slate-800 mt-0.5">{appliedCount}</p>
        </div>
        <div className="p-2.5 border border-slate-100 bg-slate-50/50 rounded-lg text-center">
          <span className="text-[8px] text-slate-400 block font-semibold uppercase">Dismissed</span>
          <p className="text-sm font-extrabold text-slate-800 mt-0.5">{dismissedCount}</p>
        </div>
        <div className="p-2.5 border border-indigo-100 bg-indigo-50/20 rounded-lg text-center">
          <span className="text-[8px] text-indigo-400 block font-semibold uppercase">Accepted</span>
          <p className="text-sm font-extrabold text-indigo-700 mt-0.5">{acceptanceRate}%</p>
        </div>
      </div>

      <div className="p-3 border border-indigo-100 bg-indigo-50/10 rounded-lg flex items-center gap-2 text-xs">
        <Sparkles className="w-4 h-4 text-indigo-600 shrink-0" />
        <p className="text-slate-600 leading-normal font-semibold">
          Applied suggestions resulted in a <span className="text-indigo-700 font-extrabold">{reductionPercentage}% reduction</span> in expectation-based return shipments!
        </p>
      </div>
    </div>
  );
}
export default RecommendationSuccess;
