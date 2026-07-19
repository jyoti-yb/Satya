import React from "react";
import { Quote } from "lucide-react";
import { cn } from "@/lib/utils";

interface EvidenceCardProps {
  source: string; // e.g. "Customer Feedback" or "Returns Log"
  content: string; // e.g. "Sleeves are too tight, does not match normal size description."
  date?: string;
  metric?: string; // e.g. "12 return complaints matched"
  className?: string;
}

export function EvidenceCard({
  source,
  content,
  date,
  metric,
  className,
}: EvidenceCardProps) {
  return (
    <div className={cn("p-3.5 border border-slate-100 bg-slate-50/50 rounded-lg space-y-2.5", className)}>
      <div className="flex justify-between items-center text-[9px] font-bold text-slate-400 uppercase tracking-wider">
        <span>{source}</span>
        {date && <span>{date}</span>}
      </div>

      <div className="flex gap-2">
        <Quote className="w-3.5 h-3.5 text-slate-300 shrink-0 mt-0.5" />
        <p className="text-[11px] text-slate-600 italic leading-relaxed">
          &quot;{content}&quot;
        </p>
      </div>

      {metric && (
        <div className="text-[10px] text-indigo-600 font-bold pt-1 border-t border-slate-200/50">
          • {metric}
        </div>
      )}
    </div>
  );
}
