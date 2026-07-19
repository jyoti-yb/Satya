"use client";

import React from "react";
import PageHeader from "@/components/layout/page-header";

export default function AdminOverviewPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Dashboard"
        description="Monitor system-wide catalog health, compliance scores, and inspect active SATYA model versions."
      />
      <div className="border-2 border-dashed border-slate-200 rounded-xl p-8 text-center text-slate-400 text-xs font-semibold">
        [Admin Dashboard Analytics Placeholder]
      </div>
    </div>
  );
}
