import React from "react";
import { AlertCircle, AlertTriangle, Info } from "lucide-react";
import { cn } from "@/lib/utils";

interface FindingCardProps {
  title: string;
  description: string;
  severity: "high" | "medium" | "low";
  className?: string;
}

export function FindingCard({ title, description, severity, className }: FindingCardProps) {
  const getColors = () => {
    switch (severity) {
      case "high":
        return "border-red-200 bg-red-50/20 text-red-800";
      case "medium":
        return "border-amber-200 bg-amber-50/20 text-amber-800";
      default:
        return "border-indigo-200 bg-indigo-50/20 text-indigo-800";
    }
  };

  const getIcon = () => {
    switch (severity) {
      case "high":
        return <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />;
      case "medium":
        return <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />;
      default:
        return <Info className="w-4 h-4 text-indigo-500 shrink-0 mt-0.5" />;
    }
  };

  return (
    <div className={cn("flex gap-2.5 p-3.5 border rounded-lg", getColors(), className)}>
      {getIcon()}
      <div className="space-y-0.5">
        <p className="text-xs font-bold text-slate-800">{title}</p>
        <p className="text-[11px] text-slate-500 leading-relaxed">{description}</p>
      </div>
    </div>
  );
}
export default FindingCard;
