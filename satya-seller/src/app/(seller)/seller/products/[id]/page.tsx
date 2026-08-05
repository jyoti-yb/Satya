"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Sparkles,
  Loader2,
  ArrowLeft,
  CheckCircle2,
  MessageCircleQuestion,
  ShieldAlert,
  Info,
  AlertTriangle,
  Wand2,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { RecommendationCard } from "@/components/intelligence/recommendation-card";
import { ConfidenceBadge } from "@/components/intelligence/confidence-badge";
import { ListingHealthCard } from "@/components/intelligence/listing-health-card";
import { ActionImpactCard } from "@/components/intelligence/action-impact-card";
import { FindingCard } from "@/components/intelligence/finding-card";
import { useAuth } from "@/lib/auth";
import { useLiveStatus } from "@/lib/use-live-status";
import { acceptFix, answerClarification, catalogHealth, type RecommendedFix } from "@/lib/api";
import {
  pct,
  tierOf,
  confLevel,
  ACTION_LABEL,
  FEATURE_LABEL,
  currentValueFor,
  suggestedValueFor,
  riskBand,
  FINDING_LABEL,
  findingSourceLabel,
} from "@/lib/satya";
import { cn } from "@/lib/utils";

const barColor = (t: string) =>
  t === "high" ? "bg-red-500" : t === "medium" ? "bg-amber-500" : "bg-green-500";

export default function ListingDetail() {
  const { token } = useAuth();
  const params = useParams();
  const sku = decodeURIComponent(String(params.id));
  const [isNew, setIsNew] = useState(false);
  useEffect(() => {
    setIsNew(new URLSearchParams(window.location.search).get("new") === "1");
  }, []);

  const { status, error, loading, setStatus } = useLiveStatus(token, sku);
  const [benchmark, setBenchmark] = useState<number>(26);
  const [acting, setActing] = useState(false);

  useEffect(() => {
    if (!token) return;
    catalogHealth(token)
      .then((d) => setBenchmark(pct(d.avg_risk) ?? 26))
      .catch(() => { });
  }, [token]);

  async function onAccept(feature: string) {
    if (!token || !status) return;
    setActing(true);
    try {
      await acceptFix(token, sku, feature);
      setStatus({ ...status, updating: true }); // flip to analyzing; live hook takes over
    } finally {
      setActing(false);
    }
  }

  async function onAnswer(attribute: string, value: unknown = true) {
    if (!token || !status) return;
    setActing(true);
    try {
      await answerClarification(token, sku, attribute, value);
      setStatus({ ...status, updating: true });
    } finally {
      setActing(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-slate-400">
        <Loader2 className="w-5 h-5 animate-spin" />
      </div>
    );
  }

  if (error || !status || !status.known) {
    return (
      <div className="flex-1">
        <BackLink />
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <p className="text-sm font-semibold text-slate-700">Listing not found</p>
          <p className="text-xs text-slate-400 mt-1">{error ?? `No listing with SKU ${sku}.`}</p>
        </div>
      </div>
    );
  }

  const p = pct(status.risk_score);
  const tier = tierOf(status.risk_score);
  const band = riskBand(status.risk_score);
  const analyzing = status.updating || status.risk_score == null;
  // top-N ranked fixes; fall back to the single recommended_fix for older payloads
  const fixes: RecommendedFix[] =
    status.recommended_fixes && status.recommended_fixes.length > 0
      ? status.recommended_fixes
      : status.recommended_fix
        ? [status.recommended_fix]
        : [];
  const fix = fixes[0] ?? null;
  const moreFixes = fixes.slice(1);
  const clar = status.clarification;
  const findings = status.findings ?? [];
  const explanation = status.explanation ?? null;
  const isMismatch = clar?.kind === "mismatch";
  const health = p == null ? null : Math.max(0, 100 - p);
  const alerts = fixes.length + (clar ? 1 : 0) + findings.length;

  return (
    <div className="flex-1 space-y-6">
      <BackLink />

      {/* header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{sku}</h1>
          <p className="text-sm text-slate-500">
            Return-risk analysis {status.version ? `· v${status.version}` : ""}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {status.confidence_tier && (
            <ConfidenceBadge
              confidence={confLevel(status.confidence_tier)}
              score={status.confidence != null ? Math.round(status.confidence * 100) : undefined}
            />
          )}
          {status.action && (
            <Badge
              variant={status.action === "APPROVE" ? "success" : status.action === "ASK_CLARIFICATION" ? "ai" : "warning"}
              className="text-[10px]"
            >
              {ACTION_LABEL[status.action] ?? status.action}
            </Badge>
          )}
        </div>
      </div>

      {isNew && analyzing && (
        <div className="flex items-center gap-2 rounded-lg border border-indigo-100 bg-indigo-50/40 px-4 py-2.5 text-xs text-indigo-700">
          <CheckCircle2 className="w-4 h-4" />
          Saved. Satya is analyzing your listing now — this updates live.
        </div>
      )}

      {/* hero risk */}
      <Card className="overflow-hidden">
        <CardContent className="p-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Return risk forecast
              </p>
              <div className="mt-1 flex items-baseline gap-2">
                <span className="text-5xl font-extrabold text-slate-900">
                  {analyzing && p == null ? "—" : `${p}%`}
                </span>
                {!analyzing && (
                  <span
                    className={cn(
                      "rounded-md px-2 py-0.5 text-xs font-bold",
                      tier === "high"
                        ? "bg-red-50 text-red-600"
                        : tier === "medium"
                          ? "bg-amber-50 text-amber-600"
                          : "bg-green-50 text-green-600"
                    )}
                  >
                    {tier.toUpperCase()}
                  </span>
                )}
              </div>
              {!analyzing && (
                <span
                  className="mt-2 inline-block rounded-full px-2.5 py-1 text-[11px] font-bold"
                  style={{ background: band.bg, color: band.text }}
                >
                  {band.label}
                </span>
              )}
            </div>
            {analyzing && (
              <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-600">
                <Loader2 className="w-4 h-4 animate-spin" /> Analyzing…
              </div>
            )}
          </div>

          {/* accurate meter with market-average marker */}
          <div className="relative mt-5 h-2.5 w-full rounded-full bg-slate-200/80">
            <div
              className={cn("h-2.5 rounded-full transition-all duration-700", barColor(tier))}
              style={{ width: `${p ?? 0}%` }}
            />
            <div
              className="absolute -top-0.5 bottom-[-2px] w-0.5 bg-slate-500"
              style={{ left: `${Math.min(benchmark, 98)}%` }}
              title={`Catalog average: ${benchmark}%`}
            />
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Your catalog average is {benchmark}%. The marker shows where this listing sits against it.
          </p>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          {/* the recommended fix */}
          {fix ? (
            <>
              <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800">
                <Sparkles className="w-4 h-4 text-indigo-500" /> Highest-impact fix
              </div>
              <RecommendationCard
                field={FEATURE_LABEL[fix.feature] ?? fix.feature}
                originalValue={currentValueFor(fix.feature, status)}
                suggestedValue={suggestedValueFor(fix.feature)}
                confidence={confLevel(status.confidence_tier)}
                impactDescription={`Return risk drops from ${p}% to ${pct(fix.new_risk)}% — about ${Math.round(
                  fix.delta * 100
                )} points lower.`}
                onApply={() => onAccept(fix.feature)}
                onDismiss={() => { }}
              />
              <ActionImpactCard
                logisticsSaved={`~${Math.round(fix.delta * 100)}%`}
                reductionRate={`${Math.round(fix.delta * 100)}%`}
                explanation={`Applying this fix is predicted to cut this listing's return probability to ${pct(
                  fix.new_risk
                )}%. Satya measures the drop by re-scoring the improved listing, not by estimating.`}
              />
            </>
          ) : (
            !analyzing &&
            status.action === "APPROVE" && (
              <div className="flex items-start gap-3 rounded-xl border border-green-200 bg-green-50/50 p-4">
                <CheckCircle2 className="w-5 h-5 text-green-600 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-bold text-slate-800">Ready to publish</p>
                  <p className="text-xs text-slate-500">
                    This listing passed Satya&apos;s audit — no high-impact fixes needed right now.
                  </p>
                </div>
              </div>
            )
          )}

          {/* other actionable fixes, ranked by their own measured impact */}
          {moreFixes.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800">
                <Sparkles className="w-4 h-4 text-slate-400" /> More ways to reduce returns
              </div>
              {moreFixes.map((mf) => (
                <div
                  key={mf.feature}
                  className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 bg-white p-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800">
                      {FEATURE_LABEL[mf.feature] ?? mf.feature}
                    </p>
                    <p className="text-[12px] text-slate-500 mt-0.5">{mf.message}</p>
                    <p className="text-[11px] text-slate-400 mt-1">
                      Predicted: {p}% → {pct(mf.new_risk)}% · about {Math.round(mf.delta * 100)} pts lower
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    className="shrink-0"
                    disabled={acting}
                    onClick={() => onAccept(mf.feature)}
                  >
                    {acting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "Apply"}
                  </Button>
                </div>
              ))}
            </div>
          )}

          {/* gated vision-LLM explanation (Phase 4) */}
          {explanation && (explanation.issue || explanation.fix) && (
            <div className="rounded-xl border border-indigo-100 bg-gradient-to-br from-indigo-50/60 to-white p-4 space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-700">
                <Wand2 className="w-4 h-4" /> Satya&apos;s read of your photo
                <Badge variant="ai" className="text-[9px] ml-1">AI</Badge>
              </div>
              {explanation.issue && (
                <p className="text-sm text-slate-700 leading-relaxed">{explanation.issue}</p>
              )}
              {explanation.fix && (
                <p className="text-sm font-semibold text-slate-900 leading-relaxed">
                  → {explanation.fix}
                </p>
              )}
            </div>
          )}

          {/* clarification — a verified photo/text contradiction offers a choice */}
          {clar && (
            <div className="rounded-xl border border-indigo-100 bg-indigo-50/10 p-4 space-y-3">
              <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-700">
                <MessageCircleQuestion className="w-4 h-4" /> One quick question
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{clar.question}</p>
              {isMismatch ? (
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="ai"
                    disabled={acting}
                    onClick={() => onAnswer(clar.attribute, clar.observed)}
                  >
                    {acting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : `Use photo: ${clar.observed}`}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={acting}
                    onClick={() => onAnswer(clar.attribute, clar.stated)}
                  >
                    Keep listing: {clar.stated}
                  </Button>
                </div>
              ) : (
                <div className="flex gap-2">
                  <Button size="sm" variant="ai" disabled={acting} onClick={() => onAnswer(clar.attribute, true)}>
                    {acting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "I've added this"}
                  </Button>
                </div>
              )}
            </div>
          )}

          {/* verified image<->text contradictions (Phase 2 vision + Phase 3 OCR) */}
          {findings.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-sm font-bold text-slate-800">
                <AlertTriangle className="w-4 h-4 text-amber-500" /> Photo vs listing checks
              </div>
              {findings.map((f, i) => (
                <div
                  key={`${f.attribute}-${i}`}
                  className="flex items-start justify-between gap-3 rounded-lg border border-amber-100 bg-amber-50/40 p-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800">
                      {FINDING_LABEL[f.attribute] ?? f.attribute}: photo shows{" "}
                      <span className="text-amber-700">{String(f.observed)}</span>, listing says{" "}
                      <span className="text-slate-500">{String(f.stated)}</span>
                    </p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      Source: {findingSourceLabel(f.source)} · {Math.round((f.confidence ?? 0) * 100)}% confident
                    </p>
                  </div>
                  <Badge variant="warning" className="text-[9px] shrink-0">mismatch</Badge>
                </div>
              ))}
            </div>
          )}

          {/* driver finding derived from the recommendation */}
          {fix && (
            <FindingCard
              severity={tier === "high" ? "high" : tier === "medium" ? "medium" : "low"}
              title={`${FEATURE_LABEL[fix.feature] ?? fix.feature} is the biggest driver`}
              description={fix.message}
            />
          )}
        </div>

        <div className="space-y-4">
          <ListingHealthCard
            score={health ?? 0}
            status={tier}
            alertsCount={alerts}
            description={
              analyzing
                ? "Satya is scoring this listing against comparable products…"
                : "Health is the inverse of forecast return risk, judged against similar listings."
            }
          />

          <Card>
            <CardContent className="p-4 space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
                <Info className="w-3.5 h-3.5 text-slate-400" /> How Satya judged this
              </div>
              <p className="text-[11px] text-slate-500 leading-relaxed">
                The forecast comes from comparable listings in the same category, gender and fabric cohort. A fix
                changes only how the listing is <em>presented</em> — the product&apos;s identity stays fixed, so the
                predicted drop is what you actually get.
              </p>
            </CardContent>
          </Card>

          {tier === "high" && !analyzing && (
            <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50/40 p-3 text-xs text-red-700">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
              <span>This listing is well above your catalog average. Applying the fix above helps most.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function BackLink() {
  return (
    <Link
      href="/seller/products"
      className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-primary transition-colors"
    >
      <ArrowLeft className="w-3.5 h-3.5" /> Back to catalog
    </Link>
  );
}
