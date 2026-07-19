import React from "react";
import { BrainCircuit, Activity } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface KnowledgeCardProps {
  fact: string;
  category: string;
  citationsCount: number;
  confidenceScore: number;
  className?: string;
}

export function KnowledgeCard({
  fact,
  category,
  citationsCount,
  confidenceScore,
  className,
}: KnowledgeCardProps) {
  return (
    <div className={cn("p-4 border border-indigo-100 bg-indigo-50/10 rounded-xl space-y-3.5", className)}>
      <div className="flex justify-between items-center">
        <span className="text-[10px] font-bold text-indigo-600 uppercase tracking-wider">
          Learned Catalog Constraint
        </span>
        <Badge variant="ai" className="text-[8px] tracking-wider font-bold">
          {category}
        </Badge>
      </div>

      <div className="flex gap-2.5">
        <BrainCircuit className="w-5 h-5 text-indigo-500 shrink-0 mt-0.5" />
        <p className="text-xs font-bold text-slate-800 leading-normal">{fact}</p>
      </div>

      <div className="flex items-center gap-4 pt-2.5 border-t border-indigo-100/50 text-[10px] text-slate-500">
        <div>
          <span className="text-slate-400 block font-semibold">Supporting Citations</span>
          <span className="font-extrabold text-slate-700">{citationsCount} return outcomes</span>
        </div>
        <div>
          <span className="text-slate-400 block font-semibold">Accuracy Score</span>
          <span className="font-extrabold text-indigo-700">{confidenceScore}% verification</span>
        </div>
      </div>
    </div>
  );
}
export default KnowledgeCard;
