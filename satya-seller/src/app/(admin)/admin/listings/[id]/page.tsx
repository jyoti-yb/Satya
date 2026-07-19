"use client";

import React from "react";
import PageHeader from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";

export default function AdminListingDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter();

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Inspect Listing: ${params.id}`}
        description="Review catalog sizing parameters, compliance scores, and recommendations logs."
        actions={
          <Button onClick={() => router.push("/admin/listings")} variant="outline" size="sm" className="flex items-center gap-1">
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Listings</span>
          </Button>
        }
      />
      <div className="border-2 border-dashed border-slate-200 rounded-xl p-8 text-center text-slate-400 text-xs font-semibold">
        [Admin Listing Audit & Inspection Console Placeholder for ID: {params.id}]
      </div>
    </div>
  );
}
