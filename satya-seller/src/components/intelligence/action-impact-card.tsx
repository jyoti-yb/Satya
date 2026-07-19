import React from "react";
import { Sparkles, TrendingDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface ActionImpactCardProps {
  logisticsSaved: string; // e.g. "₹2,400"
  reductionRate: string; // e.g. "45%"
  explanation: string;
  className?: string;
}

export function ActionImpactCard({
  logisticsSaved,
  reductionRate,
  explanation,
  className,
}: ActionImpactCardProps) {
  return (
    <div className={cn("p-4 border border-indigo-100 bg-indigo-50/10 rounded-xl space-y-3.5", className)}>
      <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-700">
        <Sparkles className="w-4 h-4 animate-pulse" />
        <span>Optimisation Impact Forecast</span>
      </div>

      <div className="grid grid-cols-2 gap-3.5">
        <div className="p-3 bg-white border border-indigo-50/50 rounded-lg">
          <span className="text-[9px] text-slate-400 block font-semibold uppercase">Estimated Savings</span>
          <p className="text-lg font-extrabold text-slate-800">{logisticsSaved}</p>
          <span className="text-[8px] text-slate-400">Logistics cost saved</span>
        </div>
        <div className="p-3 bg-white border border-indigo-50/50 rounded-lg">
          <div className="flex items-center gap-0.5 text-green-600">
            <TrendingDown className="w-3.5 h-3.5" />
            <span className="text-[9px] font-semibold uppercase">Returns cut</span>
          </div>
          <p className="text-lg font-extrabold text-green-600">{reductionRate}</p>
          <span className="text-[8px] text-slate-400">Fewer returned shipments</span>
        </div>
      </div>

      <p className="text-[11px] text-slate-500 leading-relaxed italic">
        {explanation}
      </p>
    </div>
  );
}
export default ActionImpactCard;
