import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/shared/status-badge";
import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

interface ListingHealthCardProps {
  score: number;
  status: string;
  alertsCount: number;
  description: string;
  className?: string;
}

export function ListingHealthCard({
  score,
  status,
  alertsCount,
  description,
  className,
}: ListingHealthCardProps) {
  return (
    <Card variant="ai" className={cn("overflow-hidden", className)}>
      <CardHeader className="flex flex-row items-center justify-between pb-3 p-5 border-b border-indigo-100/50 bg-indigo-50/5">
        <div className="flex items-center gap-1.5 text-indigo-700">
          <Sparkles className="w-4 h-4 animate-pulse" />
          <CardTitle className="text-xs font-bold uppercase tracking-wider">SATYA Catalog Audit</CardTitle>
        </div>
        <StatusBadge status={status} />
      </CardHeader>
      <CardContent className="p-5 space-y-4">
        <div className="flex items-baseline gap-1.5">
          <span className="text-3xl font-extrabold text-indigo-700">{score}</span>
          <span className="text-xs text-slate-400 font-semibold">/ 100 Health Score</span>
        </div>

        {/* Progress bar */}
        <div className="w-full bg-slate-200/80 rounded-full h-2">
          <div
            className="bg-gradient-to-r from-indigo-500 to-purple-600 h-2 rounded-full transition-all duration-500"
            style={{ width: `${score}%` }}
          ></div>
        </div>

        <div className="space-y-1.5 text-xs text-slate-500 leading-relaxed">
          <p>{description}</p>
          {alertsCount > 0 && (
            <p className="text-indigo-600 font-bold">
              • {alertsCount} intervention actions recommended to prevent expectations mismatch.
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
