import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface MetricCardProps {
  label: string;
  value: string | number;
  subValue?: string;
  indicatorColor?: string; // e.g. "bg-green-500"
  className?: string;
}

export function MetricCard({
  label,
  value,
  subValue,
  indicatorColor = "bg-indigo-500",
  className,
}: MetricCardProps) {
  return (
    <Card className={cn("overflow-hidden hover:shadow-xs transition-shadow duration-200", className)}>
      <div className={cn("h-1 w-full", indicatorColor)} />
      <CardHeader className="p-4 pb-1">
        <CardTitle className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
          {label}
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4 pt-0">
        <p className="text-xl font-extrabold text-slate-800">{value}</p>
        {subValue && <p className="text-[10px] text-slate-500 mt-0.5">{subValue}</p>}
      </CardContent>
    </Card>
  );
}
export default MetricCard;
