"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Plus, Loader2, Package, Search } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusBadge } from "@/components/shared/status-badge";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/lib/auth";
import { catalogHealth, type CatalogListing } from "@/lib/api";
import { pct, tierOf, titleCase } from "@/lib/satya";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

const barColor = (t: string) =>
  t === "high" ? "bg-red-500" : t === "medium" ? "bg-amber-500" : "bg-green-500";

export default function SellerProducts() {
  const { token } = useAuth();
  const tr = useT();
  const router = useRouter();
  const [rows, setRows] = useState<CatalogListing[]>([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");

  useEffect(() => {
    if (!token) return;
    catalogHealth(token)
      .then((d) => setRows(d.listings))
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, [token]);

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const list = needle
      ? rows.filter(
        (r) =>
          r.title.toLowerCase().includes(needle) ||
          r.category.toLowerCase().includes(needle) ||
          r.sku_id.toLowerCase().includes(needle)
      )
      : rows;
    return [...list].sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
  }, [rows, q]);

  return (
    <div className="flex-1">
      <PageHeader
        title={tr("cat.title")}
        description={tr("cat.subtitle")}
        actions={
          <Link href="/seller/products/new">
            <Button className="gap-1.5">
              <Plus className="w-4 h-4" /> {tr("dash.analyzeNew")}
            </Button>
          </Link>
        }
        filters={
          <div className="relative w-full max-w-xs">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={tr("cat.searchPh")}
              className="pl-9"
            />
          </div>
        }
      />

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-400">
          <Loader2 className="w-5 h-5 animate-spin" />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Package}
          title={q ? tr("cat.noMatch") : tr("cat.noneTitle")}
          description={q ? tr("cat.tryDiff") : tr("cat.noneDesc")}
          action={q ? undefined : { label: tr("cat.analyzeOne"), onClick: () => router.push("/seller/products/new") }}
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="hidden md:grid grid-cols-12 gap-3 border-b border-slate-100 px-5 py-2.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
            <div className="col-span-5">{tr("cat.col.listing")}</div>
            <div className="col-span-3">{tr("cat.col.risk")}</div>
            <div className="col-span-3">{tr("cat.col.action")}</div>
            <div className="col-span-1 text-right">{tr("cat.col.tier")}</div>
          </div>
          <ul className="divide-y divide-slate-100">
            {filtered.map((l) => {
              const p = pct(l.score);
              const t = tierOf(l.score);
              return (
                <li key={l.sku_id}>
                  <Link
                    href={`/seller/products/${encodeURIComponent(l.sku_id)}`}
                    className="grid grid-cols-12 items-center gap-3 px-5 py-3.5 hover:bg-slate-50/70 transition-colors"
                  >
                    <div className="col-span-12 md:col-span-5 min-w-0">
                      <p className="text-sm font-semibold text-slate-800 truncate">{l.title}</p>
                      <p className="text-[11px] text-slate-400">
                        {titleCase(l.category)} · {l.sku_id}
                        {l.return_count > 0 && (
                          <span className="ml-2 text-red-500 font-semibold">{l.return_count} {tr("cat.returned")}</span>
                        )}
                      </p>
                    </div>
                    <div className="col-span-8 md:col-span-3 flex items-center gap-2">
                      <div className="h-1.5 flex-1 rounded-full bg-slate-200/80">
                        <div
                          className={cn("h-1.5 rounded-full transition-all", barColor(t))}
                          style={{ width: `${p ?? 0}%` }}
                        />
                      </div>
                      <span className="w-9 text-right text-xs font-bold text-slate-700">
                        {l.updating ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin inline text-indigo-500" />
                        ) : p == null ? (
                          "—"
                        ) : (
                          `${p}%`
                        )}
                      </span>
                    </div>
                    <div className="col-span-4 md:col-span-3">
                      {l.action ? (
                        <Badge
                          variant={l.action === "APPROVE" ? "success" : l.action === "ASK_CLARIFICATION" ? "ai" : "warning"}
                          className="text-[9px]"
                        >
                          {tr("action." + l.action)}
                        </Badge>
                      ) : (
                        <span className="text-[11px] text-slate-400">{tr("common.analyzing")}</span>
                      )}
                    </div>
                    <div className="col-span-12 md:col-span-1 flex md:justify-end">
                      <StatusBadge status={t} className="w-16 justify-center" />
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>
        </Card>
      )}
    </div>
  );
}