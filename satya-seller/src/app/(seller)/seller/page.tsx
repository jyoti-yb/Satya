"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Sparkles,
  Package,
  ShieldAlert,
  CheckCircle2,
  Plus,
  Loader2,
  ArrowRight,
} from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { StatCard } from "@/components/shared/stat-card";
import { EmptyState } from "@/components/shared/empty-state";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { StatusBadge } from "@/components/shared/status-badge";
import { useAuth } from "@/lib/auth";
import { catalogHealth, type CatalogHealth } from "@/lib/api";
import { pct, tierOf, titleCase } from "@/lib/satya";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

const barColor = (t: string) =>
  t === "high" ? "bg-red-500" : t === "medium" ? "bg-amber-500" : "bg-green-500";

export default function SellerDashboard() {
  const { token, name } = useAuth();
  const t = useT();
  const router = useRouter();
  const [data, setData] = useState<CatalogHealth | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    catalogHealth(token)
      .then(setData)
      .catch(() => setData({ listings: [], avg_risk: 0, count: 0 }))
      .finally(() => setLoading(false));
  }, [token]);

  const listings = data?.listings ?? [];
  const scored = listings.filter((l) => l.score != null);
  const needAction = scored.filter(
    (l) => l.action && l.action !== "APPROVE"
  ).length;
  const ready = scored.filter((l) => l.action === "APPROVE").length;
  const avgPct = pct(data?.avg_risk ?? 0) ?? 0;
  const topRisk = [...scored].sort((a, b) => (b.score ?? 0) - (a.score ?? 0)).slice(0, 6);

  return (
    <div className="flex-1">
      <PageHeader
        title={t("dash.welcome", { name })}
        description={t("dash.subtitle")}
        actions={
          <Link href="/seller/products/new">
            <Button className="gap-1.5">
              <Plus className="w-4 h-4" /> {t("dash.analyzeNew")}
            </Button>
          </Link>
        }
      />

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-400">
          <Loader2 className="w-5 h-5 animate-spin" />
        </div>
      ) : listings.length === 0 ? (
        <EmptyState
          icon={Package}
          title={t("dash.emptyTitle")}
          description={t("dash.emptyDesc")}
          action={{ label: t("dash.emptyAction"), onClick: () => router.push("/seller/products/new") }}
        />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard title={t("dash.stat.listings")} value={data?.count ?? 0} icon={Package} description={t("dash.stat.listingsDesc")} />
            <StatCard
              title={t("dash.stat.avgRisk")}
              value={`${avgPct}%`}
              icon={Sparkles}
              isAi
              trend={{ value: tierOf(data?.avg_risk).toUpperCase(), type: avgPct >= 45 ? "negative" : "positive" }}
            />
            <StatCard
              title="Need a fix"
              value={needAction}
              icon={ShieldAlert}
              description="listings with an open action"
            />
            <StatCard title={t("dash.stat.ready")} value={ready} icon={CheckCircle2} description={t("dash.stat.readyDesc")} />
          </div>

          <Card className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
              <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800">
                <ShieldAlert className="w-4 h-4 text-primary" />
                {t("dash.highRisk")}
              </div>
              <Link
                href="/seller/products"
                className="text-xs font-semibold text-primary hover:underline flex items-center gap-1"
              >
                {t("dash.viewCatalog")} <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
            <ul className="divide-y divide-slate-100">
              {topRisk.map((l) => {
                const p = pct(l.score);
                const t = tierOf(l.score);
                return (
                  <li key={l.sku_id}>
                    <Link
                      href={`/seller/products/${encodeURIComponent(l.sku_id)}`}
                      className="flex items-center gap-4 px-5 py-3.5 hover:bg-slate-50/70 transition-colors"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-semibold text-slate-800 truncate">{l.title}</p>
                        <p className="text-[11px] text-slate-400">
                          {titleCase(l.category)} · {l.sku_id}
                        </p>
                      </div>
                      <div className="w-32 hidden sm:block">
                        <div className="h-1.5 w-full rounded-full bg-slate-200/80">
                          <div
                            className={cn("h-1.5 rounded-full transition-all", barColor(t))}
                            style={{ width: `${p ?? 0}%` }}
                          />
                        </div>
                      </div>
                      <span className="w-10 text-right text-sm font-bold text-slate-700">
                        {l.updating ? <Loader2 className="w-3.5 h-3.5 animate-spin inline text-indigo-500" /> : `${p}%`}
                      </span>
                      <StatusBadge status={t} className="w-16 justify-center" />
                    </Link>
                  </li>
                );
              })}
            </ul>
          </Card>
        </div>
      )}
    </div>
  );
}
