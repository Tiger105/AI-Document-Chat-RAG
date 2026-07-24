"""FastAPI application exposing the RAG PDF-chat API."""

from __future__ import annotations

import os
import tempfile
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import get_settings
from .rag import get_engine
from .schemas import (
    ChatRequest,
    HistoryMessage,
    HistoryResponse,
    UploadResponse,
)

settings = get_settings()

app = FastAPI(title="AI PDF Chat (RAG)", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a .pdf file.")

    if not settings.openai_api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured.")

    session_id = uuid.uuid4().hex
    suffix = ".pdf"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        engine = get_engine()
        try:
            session = engine.ingest_pdf(session_id, tmp_path, file.filename)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        return UploadResponse(
            session_id=session.session_id,
            filename=session.filename,
            num_chunks=session.num_chunks,
            num_pages=session.num_pages,
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/chat")
async def chat(req: ChatRequest) -> StreamingResponse:
    engine = get_engine()
    try:
        engine.get_session(req.session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown session. Upload a PDF first.")

    def token_stream():
        try:
            for token in engine.stream_answer(req.session_id, req.question):
                yield token
        except Exception as exc:  # surface errors into the stream
            yield f"\n\n[error] {exc}"

    return StreamingResponse(token_stream(), media_type="text/plain; charset=utf-8")


@app.get("/history/{session_id}", response_model=HistoryResponse)
def history(session_id: str) -> HistoryResponse:
    engine = get_engine()
    try:
        msgs = engine.get_history(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown session.")
    return HistoryResponse(
        session_id=session_id,
        messages=[HistoryMessage(**m) for m in msgs],
    )
