import React from "react";
import { Clock, CheckCircle2, AlertTriangle, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

interface ActivityEvent {
  title: string;
  time: string;
  type: "success" | "warning" | "audit";
  user: string;
}

interface ActivityTimelineProps {
  events: ActivityEvent[];
  className?: string;
}

export function ActivityTimeline({ events, className }: ActivityTimelineProps) {
  const getIcon = (type: string) => {
    switch (type) {
      case "success":
        return <CheckCircle2 className="w-3.5 h-3.5 text-green-500" />;
      case "warning":
        return <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />;
      default:
        return <ShieldCheck className="w-3.5 h-3.5 text-indigo-500" />;
    }
  };

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3.5", className)}>
      <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
        <Clock className="w-4 h-4 text-slate-500" />
        <span>Platform Activity Stream</span>
      </div>

      <div className="space-y-3">
        {events.map((event, idx) => (
          <div key={idx} className="flex gap-3 items-start border-b border-slate-50 pb-2.5 last:border-0 last:pb-0">
            <div className="mt-0.5 shrink-0">{getIcon(event.type)}</div>
            <div className="flex-1 min-w-0">
              <div className="flex justify-between items-baseline gap-2">
                <p className="text-xs font-semibold text-slate-700 truncate">{event.title}</p>
                <span className="text-[9px] text-slate-400 font-medium shrink-0">{event.time}</span>
              </div>
              <p className="text-[10px] text-slate-400 mt-0.5">
                Triggered by: <span className="font-semibold text-slate-500">{event.user}</span>
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
export default ActivityTimeline;
