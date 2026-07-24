"""RAG pipeline: PDF loading, chunking, embeddings, FAISS storage, streaming chat.

A single ``SessionStore`` holds one FAISS index and its conversation history per
uploaded document (keyed by session id). Everything is kept in memory, with the
FAISS index optionally persisted to disk under ``DATA_DIR``.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from typing import Iterator

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import get_settings

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions about an uploaded PDF "
    "document. Use ONLY the provided context to answer. If the answer is not "
    "contained in the context, say you don't know based on the document. Be "
    "concise and cite page numbers when relevant."
)


@dataclass
class Session:
    session_id: str
    filename: str
    vectorstore: FAISS
    num_pages: int
    num_chunks: int
    history: list[dict] = field(default_factory=list)  # {"role", "content"}


class RAGEngine:
    """Owns embeddings/LLM clients and all active sessions."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

        os.makedirs(self._settings.data_dir, exist_ok=True)

        self._embeddings = OpenAIEmbeddings(
            model=self._settings.embedding_model,
            api_key=self._settings.openai_api_key,
        )
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._settings.chunk_size,
            chunk_overlap=self._settings.chunk_overlap,
            add_start_index=True,
        )

    # -- ingestion ---------------------------------------------------------

    def ingest_pdf(self, session_id: str, pdf_path: str, filename: str) -> Session:
        """Load, chunk, embed and index a PDF, returning the new session."""
        loader = PyPDFLoader(pdf_path)
        pages: list[Document] = loader.load()
        chunks = self._splitter.split_documents(pages)
        if not chunks:
            raise ValueError("No extractable text found in the PDF.")

        vectorstore = FAISS.from_documents(chunks, self._embeddings)

        session = Session(
            session_id=session_id,
            filename=filename,
            vectorstore=vectorstore,
            num_pages=len(pages),
            num_chunks=len(chunks),
        )
        with self._lock:
            self._sessions[session_id] = session
        return session

    # -- retrieval / chat --------------------------------------------------

    def get_session(self, session_id: str) -> Session:
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return session

    def _build_messages(self, session: Session, question: str) -> list:
        docs = session.vectorstore.similarity_search(
            question, k=self._settings.retriever_k
        )
        context = "\n\n---\n\n".join(
            f"[page {d.metadata.get('page', '?')}]\n{d.page_content}" for d in docs
        )

        messages: list = [SystemMessage(content=SYSTEM_PROMPT)]
        for turn in session.history:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            else:
                messages.append(AIMessage(content=turn["content"]))

        messages.append(
            HumanMessage(
                content=(
                    f"Context from the document:\n{context}\n\n"
                    f"Question: {question}"
                )
            )
        )
        return messages

    def stream_answer(self, session_id: str, question: str) -> Iterator[str]:
        """Yield answer tokens, then persist the exchange to history."""
        session = self.get_session(session_id)
        messages = self._build_messages(session, question)

        llm = ChatOpenAI(
            model=self._settings.chat_model,
            api_key=self._settings.openai_api_key,
            streaming=True,
            temperature=0.2,
        )

        collected: list[str] = []
        for chunk in llm.stream(messages):
            token = chunk.content or ""
            if token:
                collected.append(token)
                yield token

        answer = "".join(collected)
        session.history.append({"role": "user", "content": question})
        session.history.append({"role": "assistant", "content": answer})

    def get_history(self, session_id: str) -> list[dict]:
        return self.get_session(session_id).history


_engine: RAGEngine | None = None
_engine_lock = threading.Lock()


def get_engine() -> RAGEngine:
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = RAGEngine()
    return _engine
