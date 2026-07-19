"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Send,
  Loader2,
  Mic,
  Square,
  Volume2,
  ShieldAlert,
  LifeBuoy,
  Sparkles,
  CheckCircle2,
} from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/lib/auth";
import { chat, createTicket, type ChatReply, type SuggestedTicket } from "@/lib/api";
import { cn } from "@/lib/utils";

type Msg = {
  role: "user" | "assistant";
  content: string;
  blocked?: string | null;
  suggested?: SuggestedTicket | null;
  raised?: number; // ticket id once escalated
};

const SPEECH_LANG: Record<string, string> = { en: "en-IN", hi: "hi-IN", ta: "ta-IN", te: "te-IN" };

const STARTERS = [
  "How do I lower my return risk?",
  "Why do my listings get returned?",
  "What does a Red band mean?",
];

export default function Assistant() {
  const { token, lang, name } = useAuth();
  const [msgs, setMsgs] = useState<Msg[]>([
    {
      role: "assistant",
      content: `Hi ${name ?? "there"}! I'm your Satya assistant. Ask me about your listings, your return-risk scores, or how to improve them. I can also raise a support ticket if something's not working.`,
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [msgs, busy]);

  function speak(text: string) {
    if (typeof window === "undefined" || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = SPEECH_LANG[lang] ?? "en-IN";
    window.speechSynthesis.speak(u);
  }

  async function send(text: string) {
    const message = text.trim();
    if (!message || !token || busy) return;
    setInput("");
    const history = msgs
      .filter((m) => !m.blocked)
      .map((m) => ({ role: m.role, content: m.content }));
    setMsgs((prev) => [...prev, { role: "user", content: message }]);
    setBusy(true);
    try {
      const r: ChatReply = await chat(token, message, history);
      setMsgs((prev) => [
        ...prev,
        {
          role: "assistant",
          content: r.reply,
          blocked: r.blocked,
          suggested: r.can_escalate ? r.suggested_ticket : null,
        },
      ]);
      if (autoSpeak) speak(r.reply);
    } catch {
      setMsgs((prev) => [
        ...prev,
        { role: "assistant", content: "Sorry — I couldn't reach the assistant just now." },
      ]);
    } finally {
      setBusy(false);
    }
  }

  async function toggleRecording() {
    if (recording) {
      recorderRef.current?.stop();
      return;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunksRef.current = [];
      rec.ondataavailable = (e) => e.data.size && chunksRef.current.push(e.data);
      rec.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        const { transcribeVoice } = await import("@/lib/api");
        try {
          setBusy(true);
          const file = new File([blob], "note.webm", { type: "audio/webm" });
          const res = await transcribeVoice(token!, file, lang);
          if (res.text) setInput((prev) => (prev ? prev + " " : "") + res.text);
        } finally {
          setBusy(false);
        }
      };
      rec.start();
      recorderRef.current = rec;
      setRecording(true);
    } catch {
      /* mic permission denied */
    }
  }

  async function raise(idx: number, sug: SuggestedTicket) {
    if (!token) return;
    setBusy(true);
    try {
      const t = await createTicket(token, { title: sug.title, body: sug.body, source: "chatbot" });
      setMsgs((prev) => prev.map((m, i) => (i === idx ? { ...m, suggested: null, raised: t.id } : m)));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex-1 flex flex-col h-[calc(100vh-8rem)]">
      <PageHeader
        title="Satya assistant"
        description="Grounded in your catalogue and how Satya works. It won't guess — if it can't help, it'll raise a ticket."
      />

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto space-y-4 rounded-xl border border-slate-200 bg-slate-50/40 p-4"
      >
        {msgs.map((m, i) => (
          <div key={i} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
            <div
              className={cn(
                "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
                m.role === "user"
                  ? "bg-primary text-white rounded-br-sm"
                  : m.blocked
                  ? "bg-amber-50 border border-amber-200 text-amber-900 rounded-bl-sm"
                  : "bg-white border border-slate-200 text-slate-700 rounded-bl-sm"
              )}
            >
              {m.role === "assistant" && m.blocked && (
                <div className="mb-1 flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide text-amber-600">
                  <ShieldAlert className="w-3 h-3" /> {m.blocked === "safety" ? "Blocked" : "Out of scope"}
                </div>
              )}
              <p>{m.content}</p>

              {m.role === "assistant" && !m.blocked && (
                <button
                  onClick={() => speak(m.content)}
                  className="mt-1.5 inline-flex items-center gap-1 text-[10px] font-semibold text-slate-400 hover:text-primary"
                >
                  <Volume2 className="w-3 h-3" /> Listen
                </button>
              )}

              {m.suggested && (
                <div className="mt-2 rounded-lg border border-indigo-100 bg-indigo-50/50 p-2.5">
                  <p className="text-[11px] font-semibold text-indigo-700">Raise this as a support ticket?</p>
                  <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-2">{m.suggested.title}</p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <Badge variant="ai" className="text-[9px]">{m.suggested.category}</Badge>
                    <Badge variant="warning" className="text-[9px]">{m.suggested.severity}</Badge>
                    <Button size="sm" variant="ai" className="ml-auto h-6 text-[11px]" disabled={busy}
                      onClick={() => raise(i, m.suggested!)}>
                      <LifeBuoy className="w-3 h-3 mr-1" /> Raise ticket
                    </Button>
                  </div>
                </div>
              )}
              {m.raised && (
                <div className="mt-2 flex items-center gap-1.5 text-[11px] font-semibold text-green-700">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Ticket #{m.raised} raised —{" "}
                  <Link href="/seller/support" className="underline">track it in Support</Link>
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && (
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin" /> thinking…
          </div>
        )}
        {msgs.length <= 1 && (
          <div className="flex flex-wrap gap-2 pt-2">
            {STARTERS.map((s) => (
              <button key={s} onClick={() => send(s)}
                className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600 hover:border-primary hover:text-primary">
                {s}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-3 flex items-center gap-2">
        <button
          onClick={toggleRecording}
          title={recording ? "Stop recording" : "Speak"}
          className={cn(
            "flex h-10 w-10 shrink-0 items-center justify-center rounded-full border transition-colors",
            recording ? "border-red-300 bg-red-50 text-red-600 animate-pulse" : "border-slate-200 text-slate-500 hover:text-primary"
          )}
        >
          {recording ? <Square className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send(input)}
          placeholder="Ask about your listings, scores, or a problem you're facing…"
          className="flex h-10 flex-1 rounded-full border border-input bg-white px-4 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
        />
        <button
          onClick={() => setAutoSpeak((v) => !v)}
          title="Speak replies aloud"
          className={cn(
            "flex h-10 w-10 shrink-0 items-center justify-center rounded-full border transition-colors",
            autoSpeak ? "border-indigo-300 bg-indigo-50 text-indigo-600" : "border-slate-200 text-slate-400 hover:text-primary"
          )}
        >
          <Volume2 className="w-4 h-4" />
        </button>
        <Button className="h-10 gap-1.5 rounded-full px-5" disabled={!input.trim() || busy} onClick={() => send(input)}>
          {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
        </Button>
      </div>
      <p className="mt-2 text-center text-[10px] text-slate-400">
        <Sparkles className="inline w-3 h-3" /> Answers are grounded in your catalogue + how Satya works. It won&apos;t invent policies.
      </p>
    </div>
  );
}
