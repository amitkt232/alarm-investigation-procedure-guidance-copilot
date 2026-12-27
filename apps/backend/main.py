"""FastAPI entry point for the investigation copilot."""
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from apps.backend.config import settings
from apps.backend.orchestrator import InvestigationOrchestrator
from rag.retrieval.service import DocumentRetriever

app = FastAPI(title="Alarm Investigation Copilot", version="1.0.0")
retriever = DocumentRetriever(settings.vector_store_url, settings.document_path)
engine = InvestigationOrchestrator(retriever)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class InvestigationRequest(BaseModel):
    question: str = Field(min_length=8, max_length=2000)
    asset_query: str = "Boiler Feed Pump 101"
    days: int = Field(default=90, ge=1, le=365)
    context: list[ConversationMessage] = Field(default_factory=list, max_length=8)


@app.get("/health")
def health():
    return {"status": "ok", "service": "copilot-backend"}


@app.post("/api/investigate")
async def investigate(request: InvestigationRequest):
    try:
        context = [message.model_dump() for message in request.context]
        return await engine.investigate(
            request.question, request.asset_query, request.days, context
        )
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            502, f"Investigation workflow failed: {type(exc).__name__}: {exc}"
        ) from exc
