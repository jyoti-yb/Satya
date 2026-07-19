"use client";

import React from "react";
import { X, Sparkles, AlertCircle, BarChart2 } from "lucide-react";
import { useRightPanel } from "./panel-context";
import { Button } from "@/components/ui/button";

export default function RightContextPanel() {
  const { isOpen, title, content, hidePanel } = useRightPanel();

  if (!isOpen) return null;

  return (
    <aside
      className="fixed inset-y-0 right-0 z-40 w-full sm:w-[400px] border-l border-border bg-white/80 backdrop-blur-xl shadow-xl flex flex-col animate-slide-in pt-16 transition-all duration-300"
      aria-label="Context Panel"
    >
      {/* Panel Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-border bg-gradient-to-r from-indigo-50/30 to-purple-50/10">
        <div className="flex items-center gap-2">
          <div className="p-1 rounded-md bg-indigo-50 text-indigo-600">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-800">{title}</h2>
            <p className="text-[10px] text-indigo-600 font-medium tracking-wider uppercase">
              SATYA Intelligence Active
            </p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={hidePanel}
          className="h-8 w-8 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-full"
        >
          <X className="w-4 h-4" />
        </Button>
      </div>

      {/* Panel Content */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {content ? (
          content
        ) : (
          <div className="flex flex-col items-center justify-center h-48 text-center space-y-2">
            <AlertCircle className="w-8 h-8 text-slate-300" />
            <p className="text-sm font-medium text-slate-500">No active insights</p>
            <p className="text-xs text-slate-400 max-w-xs">
              AI recommendations and catalog analysis will appear here on supported pages.
            </p>
          </div>
        )}
      </div>

      {/* Panel Footer */}
      <div className="px-6 py-4 border-t border-border bg-slate-50 text-[11px] text-slate-500 flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <BarChart2 className="w-3.5 h-3.5 text-indigo-500" />
          <span>Real-time platform telemetry</span>
        </div>
        <span className="font-mono text-slate-400">v1.0.0</span>
      </div>
    </aside>
  );
}
