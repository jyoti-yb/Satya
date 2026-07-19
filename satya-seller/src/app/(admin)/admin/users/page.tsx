"use client";

import React from "react";
import PageHeader from "@/components/layout/page-header";

export default function AdminUsersPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Sellers Registry"
        description="Verify compliance scores, catalog returns rate, and intervention approvals for registered marketplace sellers."
      />
      <div className="border-2 border-dashed border-slate-200 rounded-xl p-8 text-center text-slate-400 text-xs font-semibold">
        [Sellers Verification compliance Checklist Placeholder]
      </div>
    </div>
  );
}
