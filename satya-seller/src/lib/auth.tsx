"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

// Seed sellers from the backend (app/auth.py). Kept here only to resolve a token
// back to a display name + language for the UI; the backend is the source of truth.
export const SELLERS: Record<string, { name: string; lang: string }> = {
  seller_fatima: { name: "Fatima", lang: "hi" },
  seller_priya: { name: "Priya", lang: "ta" },
  seller_latha: { name: "Latha", lang: "te" },
};

interface AuthState {
  token: string | null;
  username: string | null;
  name: string;
  lang: string;
  setLang: (lang: string) => void;
  logout: () => void;
  setToken: (token: string | null) => void;
  ready: boolean;
}

const AuthContext = createContext<AuthState | undefined>(undefined);
const STORAGE_KEY = "satya.seller.token";
const LANG_KEY = "satya.seller.lang";
export const SUPPORTED_LANGS = ["en", "hi", "ta", "te"] as const;

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [langState, setLangState] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setTokenState(localStorage.getItem(STORAGE_KEY));
    setLangState(localStorage.getItem(LANG_KEY));
    setReady(true);
  }, []);

  const setToken = (t: string | null) => {
    setTokenState(t);
    if (t) localStorage.setItem(STORAGE_KEY, t);
    else localStorage.removeItem(STORAGE_KEY);
  };

  const setLang = (l: string) => {
    setLangState(l);
    localStorage.setItem(LANG_KEY, l);
  };

  const seller = token ? SELLERS[token] : undefined;
  // the seller's explicit choice wins; otherwise fall back to their seed language, then English
  const lang = langState ?? seller?.lang ?? "en";

  return (
    <AuthContext.Provider
      value={{
        token,
        username: token,
        name: seller?.name ?? "Seller",
        lang,
        setLang,
        setToken,
        logout: () => setToken(null),
        ready,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
