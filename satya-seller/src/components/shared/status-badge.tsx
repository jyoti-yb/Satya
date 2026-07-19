import React from "react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  status: string;
  className?: string;
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const getVariant = (str: string) => {
    const s = str.toLowerCase();
    if (s === "active" || s === "success" || s === "optimal" || s === "low") return "success";
    if (s === "review" || s === "draft" || s === "medium") return "warning";
    if (s === "warning" || s === "high" || s === "error" || s === "critical") return "destructive";
    if (s === "ai" || s === "satya") return "ai";
    return "secondary";
  };

  return (
    <Badge
      variant={getVariant(status)}
      className={cn("capitalize font-bold text-[9px] py-0.5 px-2 select-none", className)}
    >
      {status}
    </Badge>
  );
}
