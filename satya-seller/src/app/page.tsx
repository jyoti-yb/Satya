"use client";

import React from "react";
import Link from "next/link";
import {
  Sparkles,
  ArrowRight,
  Camera,
  ScanText,
  Gauge,
  Wand2,
  Mic,
  MessageCircle,
  ShieldCheck,
  Eye,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

const PLUM = "#6d28d9";
const MAGENTA = "#f43397";
const HALDI = "#f5b301";
const GREEN = "#16a34a";

export default function Landing() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* ---------- nav ---------- */}
      <header className="sticky top-0 z-50 border-b border-slate-100 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <div className="flex items-center gap-2">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-xl text-white shadow-sm"
              style={{ background: `linear-gradient(135deg, ${PLUM}, ${MAGENTA})` }}
            >
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="leading-none">
              <span className="text-lg font-extrabold tracking-tight">SATYA</span>
              <span className="ml-1 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
                Seller Studio
              </span>
            </div>
          </div>
          <nav className="hidden items-center gap-7 text-sm font-semibold text-slate-600 md:flex">
            <a href="#how" className="hover:text-slate-900">How it works</a>
            <a href="#features" className="hover:text-slate-900">What it does</a>
            <a href="#bharat" className="hover:text-slate-900">For Bharat</a>
            <a href="#about" className="hover:text-slate-900">About</a>
          </nav>
          <div className="flex items-center gap-2">
            <Link
              href="/login"
              className="hidden rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:text-slate-900 sm:block"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="hidden rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:text-slate-900 md:block"
            >
              Sign up
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-bold text-white shadow-sm transition-transform hover:scale-[1.03]"
              style={{ background: MAGENTA }}
            >
              Try the demo <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* ---------- hero ---------- */}
      <section className="relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{ background: `radial-gradient(60% 50% at 70% 0%, ${MAGENTA}, transparent), radial-gradient(50% 50% at 10% 20%, ${PLUM}, transparent)` }}
        />
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-5 py-16 md:grid-cols-2 md:py-24">
          <div>
            <span
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-bold"
              style={{ background: "#fdf2f8", color: MAGENTA }}
            >
              <Sparkles className="h-3.5 w-3.5" /> Catalogue-truth engine for Meesho sellers
            </span>
            <h1 className="mt-5 text-4xl font-extrabold leading-[1.1] tracking-tight md:text-5xl">
              Returns start with the{" "}
              <span style={{ color: MAGENTA }}>listing</span>, not the logistics.
            </h1>
            <p className="mt-5 max-w-lg text-lg leading-relaxed text-slate-600">
              Satya reads your product photo and your text, predicts how likely a listing is to
              be returned — before your first sale — and shows you the single fix that helps most.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-xl px-6 py-3.5 text-base font-bold text-white shadow-lg transition-transform hover:scale-[1.03]"
                style={{ background: `linear-gradient(135deg, ${PLUM}, ${MAGENTA})` }}
              >
                Try the live demo <ArrowRight className="h-5 w-5" />
              </Link>
              <a
                href="#how"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-6 py-3.5 text-base font-bold text-slate-700 hover:bg-slate-50"
              >
                See how it works
              </a>
            </div>
            <p className="mt-4 text-xs text-slate-400">
              No signup — one tap into a demo seller account. हिन्दी · தமிழ் · తెలుగు supported.
            </p>
          </div>

          {/* before/after visual */}
          <BeforeAfter />
        </div>
      </section>

      {/* ---------- problem strip ---------- */}
      <section className="border-y border-slate-100 bg-slate-50/60">
        <div className="mx-auto max-w-6xl px-5 py-12">
          <div className="grid gap-8 md:grid-cols-3">
            <Stat big="20–30%" small="of online fashion orders come back — most from a listing that over-promised." />
            <Stat big="Before sale" small="Satya forecasts return risk at listing time, not after the damage is done." />
            <Stat big="One fix" small="Not a report — the single highest-impact change, in your language." />
          </div>
        </div>
      </section>

      {/* ---------- how it works ---------- */}
      <section id="how" className="mx-auto max-w-6xl px-5 py-20">
        <SectionHead
          kicker="How it works"
          title="From product to publish-ready in four steps"
          sub="Every step runs on your real data — no guesswork, and Satya shows its reasoning."
        />
        <div className="mt-12 grid gap-6 md:grid-cols-4">
          <Step n={1} icon={Camera} title="Describe & upload" text="Add your product details and photos. Speak the description in Hindi, Tamil or Telugu if you like." />
          <Step n={2} icon={Eye} title="Satya reads it" text="It compares the photo against your text — colour, fabric, even price printed on the image." />
          <Step n={3} icon={Gauge} title="Get your risk band" text="A Green / Yellow / Red return-risk score, judged against comparable listings in your cohort." />
          <Step n={4} icon={Wand2} title="Apply the one fix" text="See the exact predicted drop, apply it, and watch the score fall — before you publish." />
        </div>
      </section>

      {/* ---------- band explainer ---------- */}
      <section className="border-y border-slate-100 bg-slate-50/60">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <SectionHead
            kicker="A score sellers already understand"
            title="The Green / Yellow / Red band — predicted, not reactive"
            sub="Meesho grades quality after returns pile up. Satya predicts the same band before your first sale, so you can fix it in advance."
          />
          <div className="mx-auto mt-10 grid max-w-3xl gap-4 sm:grid-cols-3">
            <BandCard color={GREEN} label="Green" desc="Low return risk. Ready to publish." />
            <BandCard color={HALDI} label="Yellow" desc="Worth improving before you go live." />
            <BandCard color={MAGENTA} label="Red" desc="High return risk. Fix the biggest driver first." />
          </div>
        </div>
      </section>

      {/* ---------- features ---------- */}
      <section id="features" className="mx-auto max-w-6xl px-5 py-20">
        <SectionHead
          kicker="What it does"
          title="A catalogue that checks itself"
          sub="Satya reads the same things a returning customer notices — and flags them before the order ships."
        />
        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <Feature icon={Eye} title="Multimodal identity" text="Understands what the product is from photo + text together, so it compares you to genuinely similar listings." />
          <Feature icon={Camera} title="Photo ↔ text checks" text="Flags when your photo's colour or fabric disagrees with what your listing says — the top 'not as described' driver." />
          <Feature icon={ScanText} title="Reads text on images" text="OCRs the fabric, size and price printed on your product image and warns you if it contradicts your listing." />
          <Feature icon={Mic} title="Voice in your language" text="Describe products by speaking — Hindi, Tamil, Telugu — and Satya writes the listing." />
          <Feature icon={MessageCircle} title="Grounded assistant" text="Ask about your catalogue and scores. It answers from your data, never guesses, and can raise a support ticket." />
          <Feature icon={ShieldCheck} title="Faithful fixes" text="The predicted risk drop is the drop you actually get — Satya re-scores the improved listing to prove it." />
        </div>
      </section>

      {/* ---------- bharat ---------- */}
      <section id="bharat" className="relative overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.06]"
          style={{ background: `radial-gradient(50% 60% at 80% 50%, ${HALDI}, transparent)` }}
        />
        <div className="mx-auto max-w-6xl px-5 py-20 text-center">
          <span
            className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-bold"
            style={{ background: "#fffbeb", color: "#b45309" }}
          >
            Building for Bharat
          </span>
          <h2 className="mx-auto mt-5 max-w-2xl text-3xl font-extrabold tracking-tight md:text-4xl">
            Built for how Bharat actually sells
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-lg text-slate-600">
            Most sellers don&apos;t write listings in English. Satya listens, reads and explains in the
            language they think in.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            {["English", "हिन्दी", "தமிழ்", "తెలుగు"].map((l) => (
              <span key={l} className="rounded-full border border-slate-200 bg-white px-5 py-2 text-sm font-bold text-slate-700 shadow-sm">
                {l}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- about ---------- */}
      <section id="about" className="border-t border-slate-100 bg-slate-50/60">
        <div className="mx-auto max-w-3xl px-5 py-20 text-center">
          <SectionHead kicker="About Satya" title="Honesty is the product" sub="" center />
          <p className="mt-6 text-lg leading-relaxed text-slate-600">
            Satya — <em>truth</em> — is built on one belief: most fashion returns aren&apos;t bad luck, they&apos;re
            broken promises. A photo that looks different from the description. A fabric that isn&apos;t what the
            buyer expected. A size that wasn&apos;t clear.
          </p>
          <p className="mt-4 text-lg leading-relaxed text-slate-600">
            We give small sellers the same expectation-matching intelligence big brands pay for — a second pair
            of eyes that catches the mismatch before the customer does, explains it plainly, and proves the fix
            works. No dashboards full of numbers. Just the truth about your listing, and the one thing to change.
          </p>
        </div>
      </section>

      {/* ---------- final CTA ---------- */}
      <section className="mx-auto max-w-6xl px-5 py-20">
        <div
          className="relative overflow-hidden rounded-3xl px-8 py-16 text-center text-white shadow-xl"
          style={{ background: `linear-gradient(135deg, ${PLUM}, ${MAGENTA})` }}
        >
          <h2 className="mx-auto max-w-2xl text-3xl font-extrabold tracking-tight md:text-4xl">
            See it on a real catalogue
          </h2>
          <p className="mx-auto mt-4 max-w-lg text-white/90">
            Jump into a demo seller account — pre-loaded listings, live scoring, the assistant, all of it.
            One tap, no signup.
          </p>
          <Link
            href="/login"
            className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-7 py-3.5 text-base font-bold shadow-lg transition-transform hover:scale-[1.03]"
            style={{ color: MAGENTA }}
          >
            Open the live demo <ArrowRight className="h-5 w-5" />
          </Link>
        </div>
      </section>

      {/* ---------- footer ---------- */}
      <footer className="border-t border-slate-100">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-5 py-8 text-sm text-slate-400 sm:flex-row">
          <div className="flex items-center gap-2">
            <div className="flex h-6 w-6 items-center justify-center rounded-lg text-white" style={{ background: MAGENTA }}>
              <Sparkles className="h-3.5 w-3.5" />
            </div>
            <span className="font-bold text-slate-600">SATYA</span>
            <span>· catalogue-truth engine</span>
          </div>
          <div className="flex items-center gap-5">
            <a href="#how" className="hover:text-slate-700">How it works</a>
            <a href="#about" className="hover:text-slate-700">About</a>
            <Link href="/login" className="font-semibold hover:text-slate-700">Sign in</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

/* ---------------- pieces ---------------- */

function SectionHead({ kicker, title, sub, center }: { kicker: string; title: string; sub?: string; center?: boolean }) {
  return (
    <div className={center ? "text-center" : "max-w-2xl"}>
      <p className="text-xs font-bold uppercase tracking-widest" style={{ color: MAGENTA }}>{kicker}</p>
      <h2 className="mt-2 text-3xl font-extrabold tracking-tight md:text-4xl">{title}</h2>
      {sub && <p className="mt-3 text-lg leading-relaxed text-slate-600">{sub}</p>}
    </div>
  );
}

function Stat({ big, small }: { big: string; small: string }) {
  return (
    <div>
      <p className="text-2xl font-extrabold" style={{ color: PLUM }}>{big}</p>
      <p className="mt-1 text-sm leading-relaxed text-slate-500">{small}</p>
    </div>
  );
}

function Step({ n, icon: Icon, title, text }: { n: number; icon: React.ComponentType<{ className?: string }>; title: string; text: string }) {
  return (
    <div className="relative rounded-2xl border border-slate-100 bg-white p-6 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: "#fdf2f8", color: MAGENTA }}>
          <Icon className="h-5 w-5" />
        </div>
        <span className="text-3xl font-extrabold text-slate-100">{n}</span>
      </div>
      <h3 className="mt-4 text-base font-bold">{title}</h3>
      <p className="mt-1.5 text-sm leading-relaxed text-slate-500">{text}</p>
    </div>
  );
}

function Feature({ icon: Icon, title, text }: { icon: React.ComponentType<{ className?: string }>; title: string; text: string }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex h-11 w-11 items-center justify-center rounded-xl" style={{ background: "#eef2ff", color: "#4f46e5" }}>
        <Icon className="h-5 w-5" />
      </div>
      <h3 className="mt-4 text-base font-bold">{title}</h3>
      <p className="mt-1.5 text-sm leading-relaxed text-slate-500">{text}</p>
    </div>
  );
}

function BandCard({ color, label, desc }: { color: string; label: string; desc: string }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-5 text-center shadow-sm">
      <div className="mx-auto h-3 w-full rounded-full" style={{ background: color }} />
      <p className="mt-3 text-lg font-extrabold" style={{ color }}>{label}</p>
      <p className="mt-1 text-xs leading-relaxed text-slate-500">{desc}</p>
    </div>
  );
}

function BeforeAfter() {
  return (
    <div className="relative">
      <div className="grid gap-4 sm:grid-cols-2">
        {/* before */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-lg">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Before</span>
            <span className="rounded-full px-2 py-0.5 text-[10px] font-bold text-white" style={{ background: MAGENTA }}>RED · 41%</span>
          </div>
          <div className="mt-3 h-24 rounded-xl" style={{ background: "linear-gradient(135deg,#1e3a8a,#1e40af)" }} />
          <p className="mt-3 text-sm font-bold">&quot;Maroon cotton kurti&quot;</p>
          <div className="mt-2 flex items-start gap-1.5 rounded-lg bg-amber-50 p-2 text-[11px] text-amber-700">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Photo looks navy blue, listing says maroon.
          </div>
        </div>
        {/* after */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-lg">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">After the fix</span>
            <span className="rounded-full px-2 py-0.5 text-[10px] font-bold text-white" style={{ background: GREEN }}>GREEN · 19%</span>
          </div>
          <div className="mt-3 h-24 rounded-xl" style={{ background: "linear-gradient(135deg,#1e3a8a,#1e40af)" }} />
          <p className="mt-3 text-sm font-bold">&quot;Navy blue cotton kurti&quot;</p>
          <div className="mt-2 flex items-start gap-1.5 rounded-lg bg-green-50 p-2 text-[11px] text-green-700">
            <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Colour now matches the photo. Risk down 22 points.
          </div>
        </div>
      </div>
    </div>
  );
}
