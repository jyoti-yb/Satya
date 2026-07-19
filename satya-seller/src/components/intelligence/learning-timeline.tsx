import React from "react";
import { CheckCircle, AlertCircle, RefreshCw, Cpu } from "lucide-react";
import { cn } from "@/lib/utils";

interface TimelineEvent {
  label: string;
  time: string;
  status: "success" | "warning" | "running";
}

interface LearningTimelineProps {
  events: TimelineEvent[];
  className?: string;
}

export function LearningTimeline({ events, className }: LearningTimelineProps) {
  const getIcon = (status: string) => {
    switch (status) {
      case "success":
        return <CheckCircle className="w-3 h-3 text-green-500" />;
      case "warning":
        return <AlertCircle className="w-3 h-3 text-amber-500" />;
      default:
        return <RefreshCw className="w-3 h-3 text-indigo-500 animate-spin" />;
    }
  };

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-4", className)}>
      <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
        <Cpu className="w-4 h-4 text-indigo-600" />
        <span>Retraining Pipeline Logs</span>
      </div>

      <div className="space-y-4 pl-3.5 relative border-l border-slate-100/80 ml-1.5 pt-1">
        {events.map((event, idx) => (
          <div key={idx} className="relative flex items-start gap-2.5">
            <span className="absolute -left-[19.5px] top-1.5 p-0.5 bg-white rounded-full">
              {getIcon(event.status)}
            </span>
            <div className="flex-1 min-w-0">
              <div className="flex justify-between items-baseline gap-2">
                <p className="text-xs font-semibold text-slate-700 truncate">{event.label}</p>
                <span className="text-[9px] text-slate-400 font-medium shrink-0">{event.time}</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-1 mt-1.5">
                <div
                  className={cn(
                    "h-1 rounded-full",
                    event.status === "success"
                      ? "bg-green-500"
                      : event.status === "warning"
                      ? "bg-amber-500"
                      : "bg-indigo-500 animate-pulse"
                  )}
                  style={{ width: event.status === "success" ? "100%" : "65%" }}
                />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
export default LearningTimeline;
