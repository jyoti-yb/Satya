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
  setToken: (token: string | null) => void;
  logout: () => void;
  ready: boolean;
}

const AuthContext = createContext<AuthState | undefined>(undefined);
const STORAGE_KEY = "satya.seller.token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setTokenState(localStorage.getItem(STORAGE_KEY));
    setReady(true);
  }, []);

  const setToken = (t: string | null) => {
    setTokenState(t);
    if (t) localStorage.setItem(STORAGE_KEY, t);
    else localStorage.removeItem(STORAGE_KEY);
  };

  const seller = token ? SELLERS[token] : undefined;

  return (
    <AuthContext.Provider
      value={{
        token,
        username: token,
        name: seller?.name ?? "Seller",
        lang: seller?.lang ?? "en",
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
