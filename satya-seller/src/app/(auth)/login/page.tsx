"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, Loader2, AlertCircle } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { login } from "@/lib/api";
import { useAuth, SELLERS } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const { setToken } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(user = username, pass = password) {
    setError(null);
    setBusy(true);
    try {
      const token = await login(user, pass);
      setToken(token);
      router.push("/seller");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sign in failed");
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col items-center gap-2 text-center">
        <div className="h-11 w-11 rounded-xl bg-gradient-to-tr from-primary to-indigo-600 flex items-center justify-center text-white shadow-md shadow-indigo-100">
          <Sparkles className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-bold tracking-tight text-slate-900">Satya for Sellers</h1>
        <p className="text-xs text-slate-500 max-w-xs leading-relaxed">
          Catch the listing mistakes that cause returns — before your product ships.
        </p>
      </div>

      <Card>
        <CardContent className="p-6 space-y-4">
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              void submit();
            }}
          >
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-600">Username</label>
              <Input
                autoFocus
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="seller_fatima"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-600">Password</label>
              <Input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="demo123"
              />
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50/60 p-2.5 text-xs text-red-700">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <Button type="submit" className="w-full" disabled={busy || !username || !password}>
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : "Sign in"}
            </Button>
          </form>

          <div className="pt-1">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2">
              Demo sellers &mdash; one tap (password demo123)
            </p>
            <div className="grid grid-cols-3 gap-2">
              {Object.entries(SELLERS).map(([id, s]) => (
                <button
                  key={id}
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setUsername(id);
                    setPassword("demo123");
                    void submit(id, "demo123");
                  }}
                  className="rounded-lg border border-slate-200 bg-slate-50/60 px-2 py-2 text-center transition-colors hover:border-primary/40 hover:bg-primary-light disabled:opacity-50"
                >
                  <span className="block text-xs font-bold text-slate-700">{s.name}</span>
                  <span className="block text-[10px] text-slate-400 uppercase">{s.lang}</span>
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
