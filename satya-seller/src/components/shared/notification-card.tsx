import React from "react";
import { CheckCircle, AlertTriangle, RefreshCw, Info } from "lucide-react";
import { cn } from "@/lib/utils";

interface NotificationCardProps {
  title: string;
  description: string;
  type: "success" | "warning" | "info" | "update";
  time?: string;
  onClick?: () => void;
  className?: string;
}

export function NotificationCard({
  title,
  description,
  type,
  time,
  onClick,
  className,
}: NotificationCardProps) {
  const getIcon = () => {
    switch (type) {
      case "success":
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case "warning":
        return <AlertTriangle className="w-4 h-4 text-amber-500" />;
      case "update":
        return <RefreshCw className="w-4 h-4 text-primary" />;
      default:
        return <Info className="w-4 h-4 text-indigo-500" />;
    }
  };

  return (
    <div
      onClick={onClick}
      className={cn(
        "p-3.5 flex gap-3 text-left border border-slate-100 rounded-lg hover:bg-slate-50/50 transition-colors duration-200",
        onClick && "cursor-pointer",
        type === "warning" && "bg-amber-50/10 border-amber-100",
        type === "info" && "bg-indigo-50/10 border-indigo-100",
        className
      )}
    >
      <div className="mt-0.5 shrink-0">{getIcon()}</div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-semibold text-slate-800 truncate">{title}</p>
          {time && <span className="text-[9px] text-slate-400 shrink-0 font-medium">{time}</span>}
        </div>
        <p className="text-[11px] text-slate-500 mt-0.5 leading-relaxed">
          {description}
        </p>
      </div>
    </div>
  );
}
