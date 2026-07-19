"use client";

import { useEffect, useRef, useState } from "react";
import { getRisk, streamStatus, type RiskStatus } from "./api";

// Loads a listing's risk status and keeps it live. Two mechanisms, belt and
// suspenders: an SSE stream pushes the score the instant the worker finishes, and a
// light poll runs whenever a job is in flight (covers accept/answer re-analysis and
// any dropped stream). Both just call setStatus, which is idempotent.
export function useLiveStatus(token: string | null, sku: string | null) {
  const [status, setStatus] = useState<RiskStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const updating = status?.updating ?? false;

  // initial load + SSE subscription
  useEffect(() => {
    if (!token || !sku) return;
    let cancelled = false;
    let stop: (() => void) | null = null;
    const apply = (s: RiskStatus) => {
      if (!cancelled) setStatus(s);
    };
    (async () => {
      try {
        apply(await getRisk(token, sku));
        setLoading(false);
        stop = streamStatus(token, sku, apply);
      } catch (e) {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "Could not load analysis");
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
      stop?.();
    };
  }, [token, sku]);

  // poll while a job is in flight
  useEffect(() => {
    if (!token || !sku) return;
    if (updating && !pollRef.current) {
      pollRef.current = setInterval(async () => {
        try {
          setStatus(await getRisk(token, sku));
        } catch {
          /* keep trying */
        }
      }, 1500);
    }
    if (!updating && pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    return () => {
      if (!updating && pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [updating, token, sku]);

  return { status, error, loading, setStatus };
}
