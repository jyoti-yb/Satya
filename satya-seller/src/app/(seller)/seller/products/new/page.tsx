"use client";

import React, { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, Loader2, Mic, AlertCircle, Wand2, Upload, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { analyzeListing, transcribeVoice, uploadImages, type ListingInput } from "@/lib/api";
import {
  CATEGORIES,
  PRODUCT_TYPES,
  GENDERS,
  FABRICS,
  FITS,
  PATTERNS,
  SLEEVES,
  NECKS,
  OCCASIONS,
  COLORS,
  titleCase,
} from "@/lib/satya";

function Select({
  label,
  value,
  onChange,
  options,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
  placeholder?: string;
}) {
  return (
    <label className="space-y-1.5 block">
      <span className="text-xs font-semibold text-slate-600">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
      >
        <option value="">{placeholder ?? "Select…"}</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {titleCase(o)}
          </option>
        ))}
      </select>
    </label>
  );
}

function Toggle({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      className={cn(
        "flex items-start justify-between gap-3 rounded-lg border p-3 text-left transition-colors",
        checked ? "border-green-200 bg-green-50/50" : "border-slate-200 bg-white hover:bg-slate-50"
      )}
    >
      <div>
        <p className="text-xs font-semibold text-slate-700">{label}</p>
        <p className="text-[10px] text-slate-400 leading-relaxed">{hint}</p>
      </div>
      <span
        className={cn(
          "mt-0.5 h-5 w-9 shrink-0 rounded-full transition-colors relative",
          checked ? "bg-green-500" : "bg-slate-300"
        )}
      >
        <span
          className={cn(
            "absolute top-0.5 h-4 w-4 rounded-full bg-white transition-all",
            checked ? "left-4" : "left-0.5"
          )}
        />
      </span>
    </button>
  );
}

export default function NewListing() {
  const { token, lang } = useAuth();
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const imgRef = useRef<HTMLInputElement>(null);
  const [photos, setPhotos] = useState<{ ref: string; name: string; url: string }[]>([]);
  const [uploading, setUploading] = useState(false);

  const [f, setF] = useState<ListingInput>({
    sku_id: `SKU-${Date.now().toString().slice(-6)}`,
    category: "kurti",
    price: 499,
    title: "",
    description: "",
    product_type: "",
    gender: GENDERS["kurti"],
    fabric: "",
    fit: "",
    pattern: "",
    sleeve: "",
    neck: "",
    occasion: "",
    primary_color: "",
    fabric_stated: false,
    size_chart_complete: false,
    color_specificity: 0,
    photo_color_match: 1,
    photo_fit_match: 1,
  });
  const [busy, setBusy] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const set = <K extends keyof ListingInput>(k: K, v: ListingInput[K]) =>
    setF((prev) => ({ ...prev, [k]: v }));

  const onCategory = (c: string) =>
    setF((prev) => ({ ...prev, category: c, product_type: "", gender: GENDERS[c] ?? "unisex" }));

  async function onVoice(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !token) return;
    setTranscribing(true);
    setVoiceNote(null);
    try {
      const res = await transcribeVoice(token, file, lang);
      if (res.text) {
        set("description", `${f.description ? f.description + " " : ""}${res.text}`.trim());
        setVoiceNote(`Transcribed via ${res.source}.`);
      } else {
        setVoiceNote("No speech detected (or transcription is not configured on the server).");
      }
    } catch {
      setVoiceNote("Could not transcribe the audio.");
    } finally {
      setTranscribing(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function onImages(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (!files.length || !token) return;
    setUploading(true);
    try {
      const refs = await uploadImages(token, files);
      const added = refs.map((ref, i) => ({
        ref,
        name: files[i]?.name ?? ref,
        url: files[i] ? URL.createObjectURL(files[i]) : "",
      }));
      setPhotos((prev) => {
        const next = [...prev, ...added];
        set("image_refs", next.map((p) => p.ref));
        return next;
      });
    } catch {
      setError("Could not upload the image(s).");
    } finally {
      setUploading(false);
      if (imgRef.current) imgRef.current.value = "";
    }
  }

  function removePhoto(ref: string) {
    setPhotos((prev) => {
      const next = prev.filter((p) => p.ref !== ref);
      set("image_refs", next.map((p) => p.ref));
      return next;
    });
  }

  async function submit() {
    if (!token) return;
    setError(null);
    setBusy(true);
    try {
      const res = await analyzeListing(token, { ...f, image_refs: photos.map((p) => p.ref) });
      router.push(`/seller/products/${encodeURIComponent(res.sku_id)}?new=1`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not submit the listing");
      setBusy(false);
    }
  }

  const canSubmit = f.sku_id && f.category && f.price > 0 && f.title;

  return (
    <div className="flex-1">
      <PageHeader
        title="Analyze a new listing"
        description="Describe the product as it really is. Satya scores its return risk and proposes the single highest-impact fix."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardContent className="p-5 space-y-4">
              <h3 className="text-sm font-bold text-slate-800">The product</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <label className="space-y-1.5 block sm:col-span-2">
                  <span className="text-xs font-semibold text-slate-600">Title</span>
                  <Input
                    value={f.title}
                    onChange={(e) => set("title", e.target.value)}
                    placeholder="e.g. Navy blue cotton anarkali kurti for women"
                  />
                </label>

                <label className="space-y-1.5 block sm:col-span-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-600">Description</span>
                    <button
                      type="button"
                      onClick={() => fileRef.current?.click()}
                      disabled={transcribing}
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-600 hover:text-indigo-700 disabled:opacity-50"
                    >
                      {transcribing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mic className="w-3.5 h-3.5" />}
                      Add voice note
                    </button>
                    <input ref={fileRef} type="file" accept="audio/*" hidden onChange={onVoice} />
                  </div>
                  <textarea
                    value={f.description}
                    onChange={(e) => set("description", e.target.value)}
                    rows={3}
                    placeholder="Speak or type details buyers care about — fabric feel, fit, occasion…"
                    className="flex w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                  />
                  {voiceNote && <p className="text-[10px] text-indigo-500">{voiceNote}</p>}
                </label>

                <Select label="Category" value={f.category} onChange={onCategory} options={CATEGORIES} />
                <Select
                  label="Product type"
                  value={f.product_type ?? ""}
                  onChange={(v) => set("product_type", v)}
                  options={PRODUCT_TYPES[f.category] ?? []}
                />
                <Select label="Gender" value={f.gender ?? ""} onChange={(v) => set("gender", v)} options={["women", "men", "unisex", "kids"]} />
                <label className="space-y-1.5 block">
                  <span className="text-xs font-semibold text-slate-600">Price (₹)</span>
                  <Input
                    type="number"
                    value={f.price}
                    onChange={(e) => set("price", Number(e.target.value))}
                    min={1}
                  />
                </label>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-5 space-y-4">
              <div>
                <h3 className="text-sm font-bold text-slate-800">Product photos</h3>
                <p className="text-[11px] text-slate-400">
                  Satya reads the photo — it becomes part of the product&apos;s identity, and it&apos;s
                  checked against your text (colour, fabric, price on the image) to catch mismatches
                  before buyers do.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                {photos.map((p) => (
                  <div key={p.ref} className="relative h-20 w-20 overflow-hidden rounded-lg border border-slate-200">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={p.url} alt={p.name} className="h-full w-full object-cover" />
                    <button
                      type="button"
                      onClick={() => removePhoto(p.ref)}
                      className="absolute right-0.5 top-0.5 rounded-full bg-black/60 p-0.5 text-white hover:bg-black/80"
                      aria-label="Remove photo"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => imgRef.current?.click()}
                  disabled={uploading}
                  className="flex h-20 w-20 flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-slate-300 text-slate-400 hover:border-indigo-300 hover:text-indigo-500 disabled:opacity-50"
                >
                  {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                  <span className="text-[10px] font-semibold">{uploading ? "Uploading" : "Add photo"}</span>
                </button>
                <input ref={imgRef} type="file" accept="image/*" multiple hidden onChange={onImages} />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-5 space-y-4">
              <div>
                <h3 className="text-sm font-bold text-slate-800">Identity attributes</h3>
                <p className="text-[11px] text-slate-400">
                  These define what the product <em>is</em> — Satya uses them to find comparable listings. They stay
                  fixed when you improve the listing.
                </p>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                <Select label="Fabric" value={f.fabric ?? ""} onChange={(v) => set("fabric", v)} options={FABRICS} />
                <Select label="Fit" value={f.fit ?? ""} onChange={(v) => set("fit", v)} options={FITS} />
                <Select label="Pattern" value={f.pattern ?? ""} onChange={(v) => set("pattern", v)} options={PATTERNS} />
                <Select label="Sleeve" value={f.sleeve ?? ""} onChange={(v) => set("sleeve", v)} options={SLEEVES} />
                <Select label="Neck" value={f.neck ?? ""} onChange={(v) => set("neck", v)} options={NECKS} />
                <Select label="Occasion" value={f.occasion ?? ""} onChange={(v) => set("occasion", v)} options={OCCASIONS} />
                <Select label="Primary colour" value={f.primary_color ?? ""} onChange={(v) => set("primary_color", v)} options={COLORS} />
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card variant="ai">
            <CardContent className="p-5 space-y-3.5">
              <div className="flex items-center gap-1.5 text-indigo-700">
                <Sparkles className="w-4 h-4" />
                <h3 className="text-xs font-bold uppercase tracking-wider">Listing quality</h3>
              </div>
              <p className="text-[11px] text-slate-500 leading-relaxed">
                How well the listing presents the product. These are the levers Satya can suggest fixing.
              </p>
              <div className="space-y-2.5">
                <Toggle
                  label="Fabric stated in listing"
                  hint="Buyers return when the material isn't mentioned."
                  checked={!!f.fabric_stated}
                  onChange={(v) => set("fabric_stated", v)}
                />
                <Toggle
                  label="Complete size chart"
                  hint="A full size chart cuts fit returns most."
                  checked={!!f.size_chart_complete}
                  onChange={(v) => set("size_chart_complete", v)}
                />
                <div className="rounded-lg border border-slate-200 bg-white p-3">
                  <p className="text-xs font-semibold text-slate-700">Colour naming</p>
                  <p className="text-[10px] text-slate-400 mb-2">How specifically the colour is named.</p>
                  <div className="grid grid-cols-3 gap-1.5">
                    {["Missing", "Vague", "Specific"].map((labelTxt, i) => (
                      <button
                        key={i}
                        type="button"
                        onClick={() => set("color_specificity", i)}
                        className={cn(
                          "rounded-md border px-2 py-1.5 text-[11px] font-semibold transition-colors",
                          f.color_specificity === i
                            ? "border-indigo-300 bg-indigo-50 text-indigo-700"
                            : "border-slate-200 text-slate-500 hover:bg-slate-50"
                        )}
                      >
                        {labelTxt}
                      </button>
                    ))}
                  </div>
                </div>
                <Toggle
                  label="Photo matches stated colour"
                  hint="Mismatched colour drives 'not as described' returns."
                  checked={f.photo_color_match === 1}
                  onChange={(v) => set("photo_color_match", v ? 1 : 0)}
                />
                <Toggle
                  label="Photo matches stated fit"
                  hint="Mismatched fit is a top return reason."
                  checked={f.photo_fit_match === 1}
                  onChange={(v) => set("photo_fit_match", v ? 1 : 0)}
                />
              </div>
            </CardContent>
          </Card>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50/60 p-3 text-xs text-red-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <Button className="w-full gap-1.5" disabled={!canSubmit || busy} onClick={submit}>
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            {busy ? "Sending…" : "Run Satya analysis"}
          </Button>
          <p className="text-center text-[10px] text-slate-400 -mt-3">
            Saves instantly. The forecast lands a moment later on the next screen.
          </p>
        </div>
      </div>
    </div>
  );
}
