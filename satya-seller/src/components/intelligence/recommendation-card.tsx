import React from "react";
import { Sparkles, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "./confidence-badge";
import { cn } from "@/lib/utils";

interface RecommendationCardProps {
  originalValue: string;
  suggestedValue: string;
  field: string;
  confidence: "high" | "medium" | "low";
  impactDescription: string;
  onApply: () => void;
  onDismiss: () => void;
  className?: string;
}

export function RecommendationCard({
  originalValue,
  suggestedValue,
  field,
  confidence,
  impactDescription,
  onApply,
  onDismiss,
  className,
}: RecommendationCardProps) {
  return (
    <div className={cn("p-4 border border-indigo-100 bg-indigo-50/5 rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center">
        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
          Suggested Action: Edit {field}
        </span>
        <ConfidenceBadge confidence={confidence} />
      </div>

      {/* Comparisons */}
      <div className="p-3 bg-white border border-indigo-100/60 rounded-lg flex items-center justify-between text-xs gap-3">
        <div className="flex-1 min-w-0">
          <span className="text-[9px] text-slate-400 block font-semibold uppercase">Current</span>
          <p className="font-semibold text-slate-500 truncate line-through">{originalValue}</p>
        </div>
        <ArrowRight className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
        <div className="flex-1 min-w-0">
          <span className="text-[9px] text-indigo-600 block font-semibold uppercase">Suggested</span>
          <p className="font-extrabold text-indigo-700 truncate">{suggestedValue}</p>
        </div>
      </div>

      <p className="text-[10px] text-slate-500 leading-relaxed italic">
        Expected Impact: {impactDescription}
      </p>

      {/* Action triggers */}
      <div className="flex gap-2 pt-1">
        <Button size="sm" variant="ai" onClick={onApply} className="text-[10px] h-7 px-2.5 cursor-pointer">
          Apply Recommendation
        </Button>
        <Button size="sm" variant="outline" onClick={onDismiss} className="text-[10px] h-7 px-2.5 cursor-pointer">
          Dismiss
        </Button>
      </div>
    </div>
  );
}
