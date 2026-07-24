# 🧠 AI PDF Chat (RAG)

Chat with your PDF documents using **Retrieval-Augmented Generation**. Upload a
PDF, and the app chunks it, generates embeddings, stores them in a FAISS vector
index, and lets you ask natural-language questions with **streaming** answers and
**conversation memory**.

Built with **Next.js**, **FastAPI**, **LangChain**, **FAISS**, and **OpenAI**.

---

## ✨ Features

- 📄 **Upload PDF** — drag-and-drop or file picker
- ✂️ **Document chunking** — recursive character splitting with overlap
- 🔢 **Embeddings** — OpenAI `text-embedding-3-small`
- 🗂️ **Vector store** — FAISS similarity search
- 💬 **Ask questions** — grounded answers over your document
- ⚡ **Streaming responses** — tokens rendered as they arrive
- 🧵 **Conversation history** — follow-up questions keep context
- 📱 **Responsive UI** — Tailwind CSS, light/dark aware
- 🐳 **Docker support** — one command to run the whole stack

---

## 🏗️ Architecture

```
┌──────────────┐        multipart upload        ┌──────────────────────────┐
│              │  ───────────────────────────▶  │  FastAPI  (backend)      │
│  Next.js UI  │                                 │                          │
│  (frontend)  │        POST /chat (stream)      │  LangChain               │
│              │  ◀───────────────────────────  │   ├─ PyPDFLoader          │
└──────────────┘        token stream             │   ├─ TextSplitter        │
                                                  │   ├─ OpenAI Embeddings   │
                                                  │   ├─ FAISS index         │
                                                  │   └─ ChatOpenAI (stream) │
                                                  └──────────────────────────┘
```

**Request flow**

1. `POST /upload` → load PDF → chunk → embed → build FAISS index → return `session_id`.
2. `POST /chat` → retrieve top-k chunks for the question → prepend history →
   stream tokens from the LLM back to the browser.
3. `GET /history/{session_id}` → fetch the stored conversation.

---

## 📁 Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI routes (/upload, /chat, /history)
│   │   ├── rag.py         # RAG engine: load, chunk, embed, FAISS, streaming
│   │   ├── config.py      # env-based settings
│   │   └── schemas.py     # Pydantic models
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── app/               # Next.js App Router (layout, page)
│   ├── components/        # FileUpload, ChatWindow, Message
│   ├── lib/api.ts         # API client + streaming reader
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🚀 Quick start (Docker)

The fastest way to run everything:

```bash
cp .env.example .env       # then edit .env and set OPENAI_API_KEY
docker compose up --build
```

- Frontend → http://localhost:3000
- Backend docs → http://localhost:8000/docs

---

## 🛠️ Local development

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # set OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.local.example .env.local # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

Open http://localhost:3000.

---

## ⚙️ Configuration

### Backend (`backend/.env`)

| Variable          | Default                    | Description                        |
| ----------------- | -------------------------- | ---------------------------------- |
| `OPENAI_API_KEY`  | —                          | **Required.** Your OpenAI API key. |
| `CHAT_MODEL`      | `gpt-4o-mini`              | Chat completion model.             |
| `EMBEDDING_MODEL` | `text-embedding-3-small`   | Embedding model.                   |
| `CHUNK_SIZE`      | `1000`                     | Characters per chunk.              |
| `CHUNK_OVERLAP`   | `150`                      | Overlap between chunks.            |
| `RETRIEVER_K`     | `4`                        | Chunks retrieved per question.     |
| `CORS_ORIGINS`    | `http://localhost:3000`    | Allowed origins (comma-separated). |
| `DATA_DIR`        | `./data`                   | Working directory for indexes.     |

### Frontend (`frontend/.env.local`)

| Variable              | Default                 | Description             |
| --------------------- | ----------------------- | ----------------------- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend base URL.       |

---

## 📡 API reference

### `POST /upload`
Multipart form with a `file` field (a `.pdf`). Returns:

```json
{ "session_id": "…", "filename": "doc.pdf", "num_chunks": 42, "num_pages": 10 }
```

### `POST /chat`
```json
{ "session_id": "…", "question": "What is this document about?" }
```
Returns a `text/plain` **streaming** response of answer tokens.

### `GET /history/{session_id}`
Returns the stored conversation:

```json
{ "session_id": "…", "messages": [{ "role": "user", "content": "…" }] }
```

---

## 📝 Notes & limitations

- Sessions and FAISS indexes are held **in memory**; restarting the backend
  clears them. For production, persist indexes to disk (`FAISS.save_local`) or a
  managed vector database, and move session state to a store like Redis.
- Uploaded PDFs are processed in a temp file and deleted immediately after
  indexing.
- Costs are incurred against your OpenAI account for embeddings and chat calls.

---

## 📄 License

MIT — use it freely.
