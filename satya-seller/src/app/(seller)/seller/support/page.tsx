"use client";

import React, { useEffect, useState } from "react";
import { Loader2, LifeBuoy, Plus, CheckCircle2, RotateCcw, Bot, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/lib/auth";
import { listTickets, createTicket, setTicketStatus, type Ticket } from "@/lib/api";
import { cn } from "@/lib/utils";

const CATEGORY_LABEL: Record<string, string> = {
  bug: "Bug",
  listing_help: "Listing help",
  payment: "Payment",
  policy: "Policy",
  other: "Other",
};

function severityVariant(s: string): "success" | "warning" | "destructive" {
  return s === "high" ? "destructive" : s === "low" ? "success" : "warning";
}
function statusVariant(s: string): "success" | "warning" | "ai" {
  return s === "resolved" ? "success" : s === "in_progress" ? "ai" : "warning";
}
const STATUS_LABEL: Record<string, string> = {
  open: "Open",
  in_progress: "In progress",
  resolved: "Resolved",
};

export default function Support() {
  const { token } = useAuth();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [sku, setSku] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [acting, setActing] = useState<number | null>(null);

  async function refresh() {
    if (!token) return;
    try {
      setTickets(await listTickets(token));
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  async function submit() {
    if (!token || !title.trim() || !body.trim()) return;
    setSubmitting(true);
    try {
      await createTicket(token, { title, body, sku_id: sku.trim() || null });
      setTitle("");
      setBody("");
      setSku("");
      setShowForm(false);
      await refresh();
    } finally {
      setSubmitting(false);
    }
  }

  async function changeStatus(id: number, status: string) {
    if (!token) return;
    setActing(id);
    try {
      const updated = await setTicketStatus(token, id, status);
      setTickets((prev) => prev.map((t) => (t.id === id ? updated : t)));
    } finally {
      setActing(null);
    }
  }

  const open = tickets.filter((t) => t.status !== "resolved").length;

  return (
    <div className="flex-1 space-y-6">
      <PageHeader
        title="Support"
        description="Raise a complaint or a bug and track it here. The Satya assistant can also open tickets for you."
        actions={
          <Button className="gap-1.5" onClick={() => setShowForm((v) => !v)}>
            {showForm ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
            {showForm ? "Cancel" : "Raise an issue"}
          </Button>
        }
      />

      {showForm && (
        <Card>
          <CardContent className="p-5 space-y-4">
            <h3 className="text-sm font-bold text-slate-800">Raise an issue</h3>
            <label className="space-y-1.5 block">
              <span className="text-xs font-semibold text-slate-600">Title</span>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Payout for last week is stuck"
              />
            </label>
            <label className="space-y-1.5 block">
              <span className="text-xs font-semibold text-slate-600">What's happening?</span>
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                rows={4}
                placeholder="Describe the problem. Satya auto-sorts it by type and urgency."
                className="flex w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              />
            </label>
            <label className="space-y-1.5 block max-w-xs">
              <span className="text-xs font-semibold text-slate-600">Related SKU (optional)</span>
              <Input value={sku} onChange={(e) => setSku(e.target.value)} placeholder="e.g. SKU-482910" />
            </label>
            <div className="flex justify-end">
              <Button disabled={!title.trim() || !body.trim() || submitting} onClick={submit} className="gap-1.5">
                {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <LifeBuoy className="w-4 h-4" />}
                Submit issue
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-400">
          <Loader2 className="w-5 h-5 animate-spin" />
        </div>
      ) : tickets.length === 0 ? (
        <EmptyState
          icon={LifeBuoy}
          title="No issues yet"
          description="When something isn't working, raise it here or ask the assistant to. You'll track every ticket from this page."
        />
      ) : (
        <div className="space-y-3">
          <p className="text-xs text-slate-500">
            {tickets.length} ticket{tickets.length === 1 ? "" : "s"} · {open} open
          </p>
          {tickets.map((t) => (
            <Card key={t.id}>
              <CardContent className="p-4">
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-bold text-slate-900">{t.title}</span>
                      {t.source === "chatbot" && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-indigo-600">
                          <Bot className="w-3 h-3" /> via assistant
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-500 leading-relaxed line-clamp-2">{t.body}</p>
                    <div className="mt-2 flex items-center gap-2 flex-wrap">
                      <Badge variant="ai" className="text-[9px]">{CATEGORY_LABEL[t.category] ?? t.category}</Badge>
                      <Badge variant={severityVariant(t.severity)} className="text-[9px]">
                        {t.severity} priority
                      </Badge>
                      <Badge variant={statusVariant(t.status)} className="text-[9px]">
                        {STATUS_LABEL[t.status] ?? t.status}
                      </Badge>
                      {t.sku_id && <span className="text-[10px] text-slate-400">· {t.sku_id}</span>}
                      <span className="text-[10px] text-slate-400">
                        · {new Date(t.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {t.status !== "resolved" ? (
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={acting === t.id}
                        onClick={() => changeStatus(t.id, "resolved")}
                        className="gap-1"
                      >
                        {acting === t.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <CheckCircle2 className="w-3.5 h-3.5" />
                        )}
                        Mark resolved
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={acting === t.id}
                        onClick={() => changeStatus(t.id, "open")}
                        className="gap-1"
                      >
                        {acting === t.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <RotateCcw className="w-3.5 h-3.5" />
                        )}
                        Reopen
                      </Button>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
