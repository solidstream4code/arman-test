"""FastAPI entrypoint for the Arman Wellness RAG assistant.

Listens on $PORT (7860 for Hugging Face Spaces). Builds the knowledge base in a
background thread on startup so the port binds fast and the health check passes.
"""
import logging
import threading

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import agent
import config
import ingest

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("assistant")

app = FastAPI(title="Arman Wellness Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS or ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_state = {"ready": False, "count": 0, "error": None}


def _build_index():
    try:
        _state["count"] = ingest.build_index()
        _state["ready"] = True
        _state["error"] = None
    except Exception as e:  # noqa: BLE001
        _state["error"] = str(e)
        log.exception("Index build failed")


@app.on_event("startup")
def _on_startup():
    threading.Thread(target=_build_index, daemon=True).start()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.get("/")
def root():
    return {
        "service": "Arman Wellness Assistant",
        "ready": _state["ready"],
        "products": _state["count"],
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ready": _state["ready"],
        "products": _state["count"],
        "error": _state["error"],
    }


@app.post("/chat")
def chat(req: ChatRequest):
    msgs = [
        {"role": m.role, "content": m.content}
        for m in req.messages
        if m.role in ("user", "assistant") and m.content
    ]
    if not msgs:
        raise HTTPException(status_code=400, detail="messages required")
    if not config.LLM_API_KEY:
        raise HTTPException(status_code=503, detail="LLM API key not configured")
    return agent.chat(msgs, index_ready=_state["ready"])


@app.post("/reindex")
def reindex(x_reindex_token: str = Header(default="")):
    """Rebuild the knowledge base from the live store catalogue (token-protected)."""
    if not config.REINDEX_TOKEN or x_reindex_token != config.REINDEX_TOKEN:
        raise HTTPException(status_code=401, detail="invalid or missing token")
    _build_index()
    if _state["error"]:
        raise HTTPException(status_code=500, detail=_state["error"])
    return {"reindexed": _state["count"]}
