export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface UploadResult {
  session_id: string;
  filename: string;
  num_chunks: number;
  num_pages: number;
}

export async function uploadPdf(file: File): Promise<UploadResult> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch(`${API_URL}/upload`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const detail = await safeDetail(res);
    throw new Error(detail ?? `Upload failed (${res.status})`);
  }
  return res.json();
}

/**
 * Stream a chat answer token-by-token. `onToken` is called for each chunk.
 */
export async function streamChat(
  sessionId: string,
  question: string,
  onToken: (token: string) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, question }),
    signal,
  });

  if (!res.ok || !res.body) {
    const detail = await safeDetail(res);
    throw new Error(detail ?? `Chat failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    onToken(decoder.decode(value, { stream: true }));
  }
}

async function safeDetail(res: Response): Promise<string | null> {
  try {
    const data = await res.json();
    return data?.detail ?? null;
  } catch {
    return null;
  }
}
