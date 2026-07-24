"use client";

import { useState } from "react";
import FileUpload from "@/components/FileUpload";
import ChatWindow from "@/components/ChatWindow";
import type { UploadResult } from "@/lib/api";

export default function Home() {
  const [session, setSession] = useState<UploadResult | null>(null);

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col px-4 py-10">
      <header className="mb-8 text-center">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
          AI PDF Chat
        </h1>
        <p className="mt-2 text-slate-500">
          Upload a PDF and ask questions. Powered by RAG — LangChain, FAISS &
          OpenAI.
        </p>
      </header>

      {session ? (
        <ChatWindow session={session} onReset={() => setSession(null)} />
      ) : (
        <FileUpload onUploaded={setSession} />
      )}

      <footer className="mt-auto pt-10 text-center text-xs text-slate-400">
        Retrieval-Augmented Generation demo · Next.js + FastAPI
      </footer>
    </main>
  );
}
