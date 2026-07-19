import React from "react";
import { LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: {
    label: string;
    onClick: () => void;
  };
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center border-2 border-dashed border-slate-200 rounded-xl space-y-4 max-w-sm mx-auto my-6">
      <div className="p-3 rounded-full bg-slate-100 text-slate-400">
        <Icon className="w-6 h-6" />
      </div>
      <div className="space-y-1">
        <h3 className="text-sm font-bold text-slate-800">{title}</h3>
        <p className="text-xs text-slate-400 leading-relaxed max-w-xs">{description}</p>
      </div>
      {action && (
        <Button onClick={action.onClick} size="sm" className="text-xs font-semibold">
          {action.label}
        </Button>
      )}
    </div>
  );
}
