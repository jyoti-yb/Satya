import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { ArrowUpRight, ArrowDownRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface StatCardProps {
  title: string;
  value: string | number;
  description?: string;
  trend?: {
    value: string | number;
    type: "positive" | "negative" | "neutral";
  };
  icon?: React.ComponentType<{ className?: string }>;
  isAi?: boolean;
}

export function StatCard({
  title,
  value,
  description,
  trend,
  icon: Icon,
  isAi,
}: StatCardProps) {
  return (
    <Card variant={isAi ? "ai" : "default"}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2 p-5">
        <CardTitle className="text-xs font-medium text-slate-500 uppercase tracking-wider">
          {title}
        </CardTitle>
        {Icon && (
          <Icon className={cn("w-4 h-4", isAi ? "text-indigo-500" : "text-slate-400")} />
        )}
      </CardHeader>
      <CardContent className="p-5 pt-0">
        <div className="text-2xl font-bold text-slate-800">{value}</div>
        <div className="flex items-center gap-1.5 mt-1">
          {trend && (
            <span
              className={cn(
                "inline-flex items-center text-[10px] font-bold rounded-sm px-1 py-0.5",
                trend.type === "positive"
                  ? "bg-green-50 text-green-700"
                  : trend.type === "negative"
                  ? "bg-red-50 text-red-700"
                  : "bg-slate-100 text-slate-600"
              )}
            >
              {trend.type === "positive" && <ArrowUpRight className="w-2.5 h-2.5 mr-0.5" />}
              {trend.type === "negative" && <ArrowDownRight className="w-2.5 h-2.5 mr-0.5" />}
              {trend.value}
            </span>
          )}
          {description && <span className="text-[10px] text-slate-400">{description}</span>}
        </div>
      </CardContent>
    </Card>
  );
}
