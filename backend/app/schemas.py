from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    session_id: str
    filename: str
    num_chunks: int
    num_pages: int


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Session returned by /upload")
    question: str = Field(..., min_length=1)


class Source(BaseModel):
    page: int | None = None
    snippet: str


class HistoryMessage(BaseModel):
    role: str
    content: str


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
