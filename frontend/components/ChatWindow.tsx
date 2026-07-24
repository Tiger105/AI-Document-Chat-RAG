"use client";

import { useEffect, useRef, useState } from "react";
import { streamChat, type UploadResult } from "@/lib/api";
import Message, { type ChatMessage } from "./Message";

interface Props {
  session: UploadResult;
  onReset: () => void;
}

export default function ChatWindow({ session, onReset }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  async function send() {
    const question = input.trim();
    if (!question || streaming) return;

    setError(null);
    setInput("");
    setMessages((prev) => [
      ...prev,
      { role: "user", content: question },
      { role: "assistant", content: "" },
    ]);
    setStreaming(true);

    try {
      await streamChat(session.session_id, question, (token) => {
        setMessages((prev) => {
          const next = [...prev];
          const last = next[next.length - 1];
          next[next.length - 1] = { ...last, content: last.content + token };
          return next;
        });
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setStreaming(false);
    }
  }

  return (
    <div className="flex h-[70vh] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-slate-100/60 shadow-sm dark:border-slate-800 dark:bg-slate-900/60">
      <header className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white/70 px-4 py-3 dark:border-slate-800 dark:bg-slate-900/70">
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold">{session.filename}</p>
          <p className="text-xs text-slate-500">
            {session.num_pages} pages · {session.num_chunks} chunks indexed
          </p>
        </div>
        <button
          onClick={onReset}
          className="shrink-0 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
        >
          New PDF
        </button>
      </header>

      <div
        ref={scrollRef}
        className="scroll-thin flex-1 space-y-3 overflow-y-auto p-4"
      >
        {messages.length === 0 && (
          <div className="flex h-full items-center justify-center text-center text-sm text-slate-500">
            <p>Ask a question about your document to get started.</p>
          </div>
        )}
        {messages.map((m, i) => (
          <Message key={i} message={m} />
        ))}
      </div>

      {error && (
        <p className="px-4 pb-1 text-xs text-red-600 dark:text-red-400">{error}</p>
      )}

      <div className="flex items-end gap-2 border-t border-slate-200 bg-white/70 p-3 dark:border-slate-800 dark:bg-slate-900/70">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void send();
            }
          }}
          rows={1}
          placeholder="Ask about the document…"
          className="max-h-32 flex-1 resize-none rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800"
        />
        <button
          onClick={() => void send()}
          disabled={streaming || !input.trim()}
          className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {streaming ? "…" : "Send"}
        </button>
      </div>
    </div>
  );
}
