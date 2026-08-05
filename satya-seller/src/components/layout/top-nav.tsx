"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Search, Sparkles, ChevronDown, LogOut, Store, Languages, Check } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/lib/auth";
import { useT } from "@/lib/i18n";

const LANG_OPTIONS: { code: string; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "ta", label: "தமிழ்" },
  { code: "te", label: "తెలుగు" },
];

export default function TopNav() {
  const router = useRouter();
  const { name, username, lang, setLang, logout } = useAuth();
  const t = useT();
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const [showLangMenu, setShowLangMenu] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);
  const langRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setShowProfileMenu(false);
      }
      if (langRef.current && !langRef.current.contains(event.target as Node)) {
        setShowLangMenu(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const initial = (name || "S").charAt(0).toUpperCase();

  return (
    <header className="fixed top-0 left-0 right-0 z-50 h-16 border-b border-slate-200/80 bg-white/70 backdrop-blur-md flex items-center justify-between px-6">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <Link href="/seller" className="flex items-center gap-2 group">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-tr from-primary to-indigo-600 flex items-center justify-center text-white shadow-md shadow-indigo-100 group-hover:scale-105 transition-transform duration-200">
            <Sparkles className="w-5 h-5" />
          </div>
          <div className="flex flex-col">
            <span className="text-lg font-bold tracking-tight bg-gradient-to-r from-slate-900 to-indigo-900 bg-clip-text text-transparent">
              SATYA
            </span>
            <span className="text-[10px] font-semibold text-slate-500 tracking-wider -mt-1">
              Seller Studio
            </span>
          </div>
        </Link>
        <span className="hidden sm:inline-block h-4 w-px bg-slate-200" />
        <Badge variant="ai" className="hidden sm:inline-flex text-[10px] tracking-wide py-0 px-2 select-none border-indigo-100">
          Catalog Intelligence
        </Badge>
      </div>

      {/* Decorative search (catalog search lives on the Catalog page) */}
      <div className="hidden md:flex items-center flex-1 max-w-md mx-8 relative">
        <div className="absolute left-3 text-slate-400">
          <Search className="w-4 h-4" />
        </div>
        <Link
          href="/seller/products"
          className="w-full h-9 pl-9 pr-3 flex items-center rounded-lg bg-slate-50 border border-slate-200 text-sm text-slate-400 hover:bg-white hover:border-primary/40 transition-all"
        >
          {t("topnav.search")}
        </Link>
      </div>

      {/* Account */}
      <div className="flex items-center gap-2">
        {/* Language switcher */}
        <div className="relative" ref={langRef}>
          <button
            onClick={() => setShowLangMenu((v) => !v)}
            className="flex items-center gap-1.5 px-2 py-1.5 rounded-lg text-slate-600 hover:text-slate-800 hover:bg-slate-50 transition-colors cursor-pointer"
            aria-label="Change language"
          >
            <Languages className="w-4 h-4" />
            <span className="text-xs font-semibold uppercase">{lang}</span>
            <ChevronDown className="w-3 h-3 text-slate-400" />
          </button>
          {showLangMenu && (
            <div className="absolute right-0 mt-2 w-44 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl animate-fade-in text-left z-50">
              <p className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {t("topnav.language")}
              </p>
              {LANG_OPTIONS.map((o) => (
                <button
                  key={o.code}
                  onClick={() => {
                    setLang(o.code);
                    setShowLangMenu(false);
                  }}
                  className="w-full flex items-center justify-between px-3 py-2 text-xs rounded-lg text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  <span>{o.label}</span>
                  {lang === o.code && <Check className="w-3.5 h-3.5 text-primary" />}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="relative" ref={profileRef}>
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center gap-2 p-1.5 rounded-lg text-slate-600 hover:text-slate-800 hover:bg-slate-50 transition-colors cursor-pointer"
            aria-label="Account menu"
          >
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-primary/15 to-indigo-100 border border-indigo-200 flex items-center justify-center text-xs font-bold text-indigo-700">
              {initial}
            </div>
            <span className="hidden sm:inline-block text-xs font-medium">{name}</span>
            <ChevronDown className="w-3 h-3 text-slate-400" />
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl animate-fade-in text-left z-50">
              <div className="px-3 py-2 border-b border-slate-100 mb-1">
                <p className="text-xs font-semibold text-slate-800 flex items-center gap-1.5">
                  <Store className="w-3.5 h-3.5 text-primary" /> {name}
                </p>
                <p className="text-[10px] text-slate-400 truncate">
                  {username} · {t("topnav.langWord")} {lang.toUpperCase()}
                </p>
              </div>
              <button
                className="w-full flex items-center gap-2 px-3 py-2 text-xs rounded-lg text-red-600 hover:bg-red-50 cursor-pointer"
                onClick={() => {
                  setShowProfileMenu(false);
                  logout();
                  router.push("/login");
                }}
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>{t("topnav.signout")}</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
