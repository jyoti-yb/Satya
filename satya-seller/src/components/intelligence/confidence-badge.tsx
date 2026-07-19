import React from "react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface ConfidenceBadgeProps {
  confidence: "high" | "medium" | "low";
  score?: number;
  className?: string;
}

export function ConfidenceBadge({ confidence, score, className }: ConfidenceBadgeProps) {
  const getLabel = () => {
    const percentage = score !== undefined ? ` (${score}%)` : "";
    switch (confidence) {
      case "high":
        return `High Confidence${percentage}`;
      case "medium":
        return `Medium Confidence${percentage}`;
      default:
        return `Low Confidence${percentage}`;
    }
  };

  const getVariant = () => {
    switch (confidence) {
      case "high":
        return "success";
      case "medium":
        return "warning";
      default:
        return "destructive";
    }
  };

  return (
    <Badge
      variant={getVariant()}
      className={cn("text-[9px] font-bold py-0.5 px-2 select-none capitalize", className)}
    >
      {getLabel()}
    </Badge>
  );
}
export default ConfidenceBadge;
