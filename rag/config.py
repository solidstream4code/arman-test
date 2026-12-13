"""Environment-driven configuration for the Arman Wellness RAG assistant.

Everything is configurable via env vars so the same image runs locally, on a
Hugging Face Space, or anywhere else. Sensible free-tier defaults are baked in.
"""
import os
from pathlib import Path


def _load_dotenv():
    """Load a local .env (no dependency). Env vars already set always win."""
    path = Path(__file__).resolve().parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv()


def _bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


# --- LLM (OpenAI-compatible; defaults to Groq's free API) -------------------
# Works with any OpenAI-compatible endpoint: Groq, OpenAI, OpenRouter, Together,
# a local server, etc. Just change LLM_BASE_URL + LLM_MODEL + LLM_API_KEY.
LLM_API_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.4"))

# --- Store API: the source of product knowledge -----------------------------
STORE_API_URL = os.environ.get("STORE_API_URL", "https://api.arman.com.ng").rstrip("/")

# --- Embeddings (local, CPU, via fastembed/ONNX) ----------------------------
EMBED_MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
# bge models retrieve better when the query carries this instruction prefix.
QUERY_PREFIX = os.environ.get(
    "QUERY_PREFIX", "Represent this sentence for searching relevant passages: "
)

# --- Vector store backend ---------------------------------------------------
# "upstash" (default): Upstash Vector — a free, serverless cloud vector DB that
#   also does the embeddings server-side, so NOTHING heavy runs on the VM. Ideal
#   for a tiny (1GB) instance. Set UPSTASH_VECTOR_REST_URL/TOKEN below.
# "memory": in-process numpy cosine search (needs local fastembed embeddings).
# "weaviate": Weaviate, embedded or Cloud (needs local fastembed embeddings).
VECTOR_BACKEND = os.environ.get("VECTOR_BACKEND", "upstash").strip().lower()

# --- Upstash Vector (used when VECTOR_BACKEND=upstash) -----------------------
# Create a free index at https://console.upstash.com/vector with an embedding
# model (e.g. BAAI/bge-small-en-v1.5) so you can query by text. Then copy its
# REST URL + token here. The VM never runs an embedding model.
UPSTASH_VECTOR_REST_URL = os.environ.get("UPSTASH_VECTOR_REST_URL", "").strip()
UPSTASH_VECTOR_REST_TOKEN = os.environ.get("UPSTASH_VECTOR_REST_TOKEN", "").strip()

# --- Weaviate vector store (used when VECTOR_BACKEND=weaviate) ---------------
# Leave WEAVIATE_URL empty to run Weaviate EMBEDDED inside this container.
# Set it to a Weaviate Cloud REST endpoint (+ WEAVIATE_API_KEY) for a managed
# cluster — recommended if you want Weaviate on a small free instance.
WEAVIATE_URL = os.environ.get("WEAVIATE_URL", "").strip()
WEAVIATE_API_KEY = os.environ.get("WEAVIATE_API_KEY", "").strip()
WEAVIATE_PERSIST = os.environ.get("WEAVIATE_PERSIST", "/tmp/weaviate-data")
WEAVIATE_CLASS = "Product"

# --- Retrieval tuning -------------------------------------------------------
TOP_K = int(os.environ.get("TOP_K", "5"))
# Cosine distance in [0, 2]; lower = more similar. Matches farther than this are
# treated as "no good match" and the assistant refers the customer to the store.
MAX_DISTANCE = float(os.environ.get("MAX_DISTANCE", "0.55"))

# --- Store contact (fallback when the API can't be reached) -----------------
STORE_NAME = os.environ.get("STORE_NAME", "Arman Wellness Enterprise")
STORE_PHONE = os.environ.get("STORE_PHONE", "+2348140232635")
STORE_ADDRESS = os.environ.get(
    "STORE_ADDRESS", "Gidan Mango Junction, along Bida road, Minna, Niger State"
)

# --- Ops --------------------------------------------------------------------
REINDEX_TOKEN = os.environ.get("REINDEX_TOKEN", "").strip()
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
PORT = int(os.environ.get("PORT", "7860"))
MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "20"))
