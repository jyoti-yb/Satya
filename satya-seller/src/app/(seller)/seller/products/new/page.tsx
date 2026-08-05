"use client";

import React, { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Sparkles, Loader2, Mic, AlertCircle, Wand2, Upload, X,
  Camera, ScanText, Gauge, Ruler, Eye, ChevronDown, FlaskConical,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { analyzeListing, transcribeVoice, uploadImages, type ListingInput } from "@/lib/api";
import {
  CATEGORIES, PRODUCT_TYPES, GENDERS, FABRICS, FITS, PATTERNS,
  SLEEVES, NECKS, OCCASIONS, COLORS, titleCase,
} from "@/lib/satya";
import { useT } from "@/lib/i18n";

function Select({ label, value, onChange, options, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; options: string[]; placeholder?: string;
}) {
  const t = useT();
  return (
    <label className="space-y-1.5 block">
      <span className="text-xs font-semibold text-slate-600">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
      >
        <option value="">{placeholder ?? t("new.selectPh")}</option>
        {options.map((o) => (
          <option key={o} value={o}>{titleCase(o)}</option>
        ))}
      </select>
    </label>
  );
}

function Toggle({ label, hint, checked, onChange }: {
  label: string; hint: string; checked: boolean; onChange: (v: boolean) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      className={cn(
        "flex items-start justify-between gap-3 rounded-lg border p-3 text-left transition-colors w-full",
        checked ? "border-green-200 bg-green-50/50" : "border-slate-200 bg-white hover:bg-slate-50"
      )}
    >
      <div>
        <p className="text-xs font-semibold text-slate-700">{label}</p>
        <p className="text-[10px] text-slate-400 leading-relaxed">{hint}</p>
      </div>
      <span className={cn("mt-0.5 h-5 w-9 shrink-0 rounded-full transition-colors relative", checked ? "bg-green-500" : "bg-slate-300")}>
        <span className={cn("absolute top-0.5 h-4 w-4 rounded-full bg-white transition-all", checked ? "left-4" : "left-0.5")} />
      </span>
    </button>
  );
}

export default function NewListing() {
  const { token, lang } = useAuth();
  const t = useT();
  const CHECKS = [
    { icon: Eye, text: t("new.check.color") },
    { icon: ScanText, text: t("new.check.ocr") },
    { icon: Camera, text: t("new.check.fit") },
    { icon: Gauge, text: t("new.check.cohort") },
  ];
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const imgRef = useRef<HTMLInputElement>(null);
  const [photos, setPhotos] = useState<{ ref: string; name: string; url: string }[]>([]);
  const [uploading, setUploading] = useState(false);

  const [f, setF] = useState<ListingInput>({
    sku_id: `SKU-${Date.now().toString().slice(-6)}`,
    category: "kurti", price: 499, title: "", description: "",
    product_type: "", gender: GENDERS["kurti"], fabric: "", fit: "", pattern: "",
    sleeve: "", neck: "", occasion: "", primary_color: "",
    size_chart_complete: false,
  });
  const [busy, setBusy] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // demo-only overrides for the machine-detected signals (clearly separated from the seller flow)
  const [demoOpen, setDemoOpen] = useState(false);
  const [demo, setDemo] = useState<{ on: boolean; photo_color_match: number; photo_fit_match: number }>({
    on: false, photo_color_match: 1, photo_fit_match: 1,
  });

  const set = <K extends keyof ListingInput>(k: K, v: ListingInput[K]) =>
    setF((prev) => ({ ...prev, [k]: v }));

  const onCategory = (c: string) =>
    setF((prev) => ({ ...prev, category: c, product_type: "", gender: GENDERS[c] ?? "unisex" }));

  async function onVoice(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !token) return;
    setTranscribing(true); setVoiceNote(null);
    try {
      const res = await transcribeVoice(token, file, lang);
      if (res.text) {
        set("description", `${f.description ? f.description + " " : ""}${res.text}`.trim());
        setVoiceNote(t("new.voiceTranscribed", { source: res.source }));
      } else setVoiceNote(t("new.voiceNone"));
    } catch { setVoiceNote(t("new.voiceErr")); }
    finally { setTranscribing(false); if (fileRef.current) fileRef.current.value = ""; }
  }

  async function onImages(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (!files.length || !token) return;
    setUploading(true);
    try {
      const refs = await uploadImages(token, files);
      const added = refs.map((ref, i) => ({ ref, name: files[i]?.name ?? ref, url: files[i] ? URL.createObjectURL(files[i]) : "" }));
      setPhotos((prev) => [...prev, ...added]);
    } catch { setError(t("new.errUpload")); }
    finally { setUploading(false); if (imgRef.current) imgRef.current.value = ""; }
  }

  function removePhoto(ref: string) {
    setPhotos((prev) => prev.filter((p) => p.ref !== ref));
  }

  // Disclosure quality (fabric_stated, color_specificity) is derived server-side from the
  // seller's own copy — see the backend's ml/text_signals.py — so we deliberately do NOT
  // send it from here. That keeps identity (the fabric/colour the seller picked) separate
  // from disclosure quality (whether they actually named it in the listing), which is what
  // lets the fix planner recommend more than just the size chart. Photo↔text matches default
  // to "assume fine"; the real image checks override them server-side once a photo is
  // analysed. Demo mode can force a mismatch.
  function derivedPayload(): ListingInput {
    return {
      ...f,
      photo_color_match: demo.on ? demo.photo_color_match : 1,
      photo_fit_match: demo.on ? demo.photo_fit_match : 1,
      image_refs: photos.map((p) => p.ref),
    };
  }

  async function submit() {
    if (!token) return;
    setError(null); setBusy(true);
    try {
      const res = await analyzeListing(token, derivedPayload(), lang);
      router.push(`/seller/products/${encodeURIComponent(res.sku_id)}?new=1`);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("new.errSubmit"));
      setBusy(false);
    }
  }

  const canSubmit = f.sku_id && f.category && f.price > 0 && f.title;

  return (
    <div className="flex-1">
      {/* promise header */}
      <div className="mb-6 rounded-2xl border border-indigo-100 bg-gradient-to-br from-indigo-50/70 to-white p-5">
        <div className="flex items-center gap-2 text-indigo-700">
          <Wand2 className="w-4 h-4" />
          <h1 className="text-lg font-extrabold tracking-tight text-slate-900">{t("new.headerTitle")}</h1>
        </div>
        <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-600">
          {t("new.headerSub")}{" "}
          <span className="font-semibold text-slate-800">{t("new.headerSubBold")}</span>
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* THE PRODUCT */}
          <Card>
            <CardContent className="p-5 space-y-4">
              <h3 className="text-sm font-bold text-slate-800">{t("new.product")}</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <label className="space-y-1.5 block sm:col-span-2">
                  <span className="text-xs font-semibold text-slate-600">{t("new.title")}</span>
                  <Input value={f.title} onChange={(e) => set("title", e.target.value)}
                    placeholder={t("new.titlePh")} />
                </label>
                <label className="space-y-1.5 block sm:col-span-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-600">{t("new.desc")}</span>
                    <button type="button" onClick={() => fileRef.current?.click()} disabled={transcribing}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-600 hover:text-indigo-700 disabled:opacity-50">
                      {transcribing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mic className="w-3.5 h-3.5" />}
                      {t("new.voiceNote")}
                    </button>
                    <input ref={fileRef} type="file" accept="audio/*" hidden onChange={onVoice} />
                  </div>
                  <textarea value={f.description} onChange={(e) => set("description", e.target.value)} rows={3}
                    placeholder={t("new.descPh")}
                    className="flex w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring" />
                  {voiceNote && <p className="text-[10px] text-indigo-500">{voiceNote}</p>}
                </label>
                <Select label={t("new.category")} value={f.category} onChange={onCategory} options={CATEGORIES} />
                <Select label={t("new.productType")} value={f.product_type ?? ""} onChange={(v) => set("product_type", v)} options={PRODUCT_TYPES[f.category] ?? []} />
                <Select label={t("new.gender")} value={f.gender ?? ""} onChange={(v) => set("gender", v)} options={["women", "men", "unisex", "kids"]} />
                <label className="space-y-1.5 block">
                  <span className="text-xs font-semibold text-slate-600">{t("new.price")}</span>
                  <Input type="number" value={f.price} onChange={(e) => set("price", Number(e.target.value))} min={1} />
                </label>
              </div>
            </CardContent>
          </Card>

          {/* PHOTOS */}
          <Card>
            <CardContent className="p-5 space-y-4">
              <div>
                <h3 className="text-sm font-bold text-slate-800">{t("new.photos")}</h3>
                <p className="text-[11px] text-slate-400">{t("new.photosDesc")}</p>
              </div>
              <div className="flex flex-wrap gap-3">
                {photos.map((p) => (
                  <div key={p.ref} className="relative h-20 w-20 overflow-hidden rounded-lg border border-slate-200">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={p.url} alt={p.name} className="h-full w-full object-cover" />
                    <button type="button" onClick={() => removePhoto(p.ref)}
                      className="absolute right-0.5 top-0.5 rounded-full bg-black/60 p-0.5 text-white hover:bg-black/80" aria-label="Remove photo">
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
                <button type="button" onClick={() => imgRef.current?.click()} disabled={uploading}
                  className="flex h-20 w-20 flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-slate-300 text-slate-400 hover:border-indigo-300 hover:text-indigo-500 disabled:opacity-50">
                  {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                  <span className="text-[10px] font-semibold">{uploading ? t("new.uploading") : t("new.addPhoto")}</span>
                </button>
                <input ref={imgRef} type="file" accept="image/*" multiple hidden onChange={onImages} />
              </div>
            </CardContent>
          </Card>

          {/* IDENTITY */}
          <Card>
            <CardContent className="p-5 space-y-4">
              <div>
                <h3 className="text-sm font-bold text-slate-800">{t("new.whatItIs")}</h3>
                <p className="text-[11px] text-slate-400">{t("new.whatItIsDesc")}</p>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                <Select label={t("new.fabric")} value={f.fabric ?? ""} onChange={(v) => set("fabric", v)} options={FABRICS} />
                <Select label={t("new.fit")} value={f.fit ?? ""} onChange={(v) => set("fit", v)} options={FITS} />
                <Select label={t("new.pattern")} value={f.pattern ?? ""} onChange={(v) => set("pattern", v)} options={PATTERNS} />
                <Select label={t("new.sleeve")} value={f.sleeve ?? ""} onChange={(v) => set("sleeve", v)} options={SLEEVES} />
                <Select label={t("new.neck")} value={f.neck ?? ""} onChange={(v) => set("neck", v)} options={NECKS} />
                <Select label={t("new.occasion")} value={f.occasion ?? ""} onChange={(v) => set("occasion", v)} options={OCCASIONS} />
                <Select label={t("new.primaryColour")} value={f.primary_color ?? ""} onChange={(v) => set("primary_color", v)} options={COLORS} />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* SIDEBAR */}
        <div className="space-y-6">
          {/* the ONE real seller question */}
          <Card variant="ai">
            <CardContent className="p-5 space-y-3">
              <div className="flex items-center gap-1.5 text-indigo-700">
                <Ruler className="w-4 h-4" />
                <h3 className="text-xs font-bold uppercase tracking-wider">{t("new.oneQ")}</h3>
              </div>
              <Toggle
                label={t("new.sizeToggle")}
                hint={t("new.sizeHint")}
                checked={!!f.size_chart_complete}
                onChange={(v) => set("size_chart_complete", v)}
              />
            </CardContent>
          </Card>

          {/* what Satya checks automatically */}
          <Card>
            <CardContent className="p-5 space-y-3">
              <div className="flex items-center gap-1.5 text-slate-800">
                <Sparkles className="w-4 h-4 text-indigo-500" />
                <h3 className="text-xs font-bold uppercase tracking-wider">{t("new.whatCheck")}</h3>
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed">{t("new.whatCheckDesc")}</p>
              <ul className="space-y-2">
                {CHECKS.map((c) => (
                  <li key={c.text} className="flex items-start gap-2 text-xs text-slate-600">
                    <c.icon className="w-3.5 h-3.5 shrink-0 mt-0.5 text-indigo-400" />
                    <span>{c.text}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* demo controls — clearly separated from the seller flow */}
          <div className="rounded-xl border border-dashed border-amber-300 bg-amber-50/40">
            <button type="button" onClick={() => setDemoOpen((v) => !v)}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left">
              <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-amber-700">
                <FlaskConical className="w-3.5 h-3.5" /> {t("new.demo")}
              </span>
              <ChevronDown className={cn("w-4 h-4 text-amber-500 transition-transform", demoOpen && "rotate-180")} />
            </button>
            {demoOpen && (
              <div className="space-y-2.5 px-4 pb-4">
                <p className="text-[10px] text-amber-700/80 leading-relaxed">{t("new.demoDesc")}</p>
                <label className="flex items-center gap-2 text-[11px] font-semibold text-slate-700">
                  <input type="checkbox" checked={demo.on} onChange={(e) => setDemo((d) => ({ ...d, on: e.target.checked }))} />
                  {t("new.demoSimulate")}
                </label>
                {demo.on && (
                  <div className="space-y-2">
                    <Toggle label={t("new.demoColor")} hint={t("new.demoColorHint")}
                      checked={demo.photo_color_match === 1} onChange={(v) => setDemo((d) => ({ ...d, photo_color_match: v ? 1 : 0 }))} />
                    <Toggle label={t("new.demoFit")} hint={t("new.demoFitHint")}
                      checked={demo.photo_fit_match === 1} onChange={(v) => setDemo((d) => ({ ...d, photo_fit_match: v ? 1 : 0 }))} />
                  </div>
                )}
              </div>
            )}
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50/60 p-3 text-xs text-red-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <Button className="w-full gap-1.5" disabled={!canSubmit || busy} onClick={submit}>
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            {busy ? t("new.sending") : t("new.run")}
          </Button>
          <p className="text-center text-[10px] text-slate-400 -mt-3">
            {!canSubmit ? t("new.needTitle") : t("new.savesInstantly")}
          </p>
        </div>
      </div>
    </div>
  );
}