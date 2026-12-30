
import json
import os
import urllib.request
import urllib.error

from pathlib import Path
from functools import lru_cache
from http.server import BaseHTTPRequestHandler

import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

VECTORS_PATH = Path(
    os.environ.get(
        "RAG_VECTORS_PATH",
        str(ROOT / "rag" / "vectors.f16.npy")
    )
)

CHUNKS_PATH = Path(
    os.environ.get(
        "RAG_CHUNKS_PATH",
        str(ROOT / "rag" / "chunks.jsonl")
    )
)

EMBEDDING_MODEL = "@cf/qwen/qwen3-embedding-0.6b"

CLOUDFLARE_ACCOUNT_ID = os.environ.get(
    "CLOUDFLARE_ACCOUNT_ID",
    ""
).strip()

CLOUDFLARE_API_TOKEN = os.environ.get(
    "CLOUDFLARE_API_TOKEN",
    ""
).strip()

EMBEDDING_URL = (
    "https://api.cloudflare.com/client/v4/accounts/"
    f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{EMBEDDING_MODEL}"
)

QUERY_INSTRUCTION = (
    "Given a Kubernetes documentation search query, "
    "retrieve relevant passages that answer the query."
)

EXPECTED_DIM = 1024
DEFAULT_TOP_K = 5
MAX_TOP_K = 20


# ============================================================
# LOAD DATABASE
# ============================================================

@lru_cache(maxsize=1)
def load_database():

    if not VECTORS_PATH.exists():
        raise FileNotFoundError(
            f"Vectors file not found: {VECTORS_PATH}"
        )

    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(
            f"Chunks file not found: {CHUNKS_PATH}"
        )

    vectors = np.load(
        VECTORS_PATH,
        mmap_mode="r"
    )

    if vectors.ndim != 2:
        raise RuntimeError(
            f"Invalid vectors shape: {vectors.shape}"
        )

    if vectors.shape[1] != EXPECTED_DIM:
        raise RuntimeError(
            f"Expected {EXPECTED_DIM} dimensions, "
            f"got {vectors.shape[1]}"
        )

    if vectors.shape[0] == 0:
        raise RuntimeError("Vector database is empty")

    chunks = []

    with CHUNKS_PATH.open(
        "r",
        encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(file, 1):

            if not line.strip():
                continue

            try:
                item = json.loads(line)

            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    f"Invalid JSON at line {line_number}: {exc}"
                )

            if not isinstance(item, dict):
                raise RuntimeError(
                    f"Invalid chunk at line {line_number}"
                )

            if not item.get("id"):
                raise RuntimeError(
                    f"Missing ID at line {line_number}"
                )

            # Original JSONL field is "text", not "content".
            text = item.get("text")

            if not isinstance(text, str) or not text.strip():
                raise RuntimeError(
                    f"Missing text at line {line_number}"
                )

            # Normalize field for RAG API.
            item["content"] = text

            chunks.append(item)

    if len(chunks) != vectors.shape[0]:
        raise RuntimeError(
            "Database alignment error: "
            f"{len(chunks)} chunks vs "
            f"{vectors.shape[0]} vectors"
        )

    return vectors, chunks


# ============================================================
# QUERY EMBEDDING — CLOUDFLARE WORKERS AI
# ============================================================

def create_query_embedding(query):

    if not CLOUDFLARE_ACCOUNT_ID:
        raise RuntimeError(
            "CLOUDFLARE_ACCOUNT_ID is not configured"
        )

    if not CLOUDFLARE_API_TOKEN:
        raise RuntimeError(
            "CLOUDFLARE_API_TOKEN is not configured"
        )

    payload = {
        "queries": [query],
        "instruction": QUERY_INSTRUCTION
    }

    request = urllib.request.Request(
        EMBEDDING_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=45
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:

        details = exc.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Cloudflare Embedding API error "
            f"{exc.code}: {details}"
        )

    except urllib.error.URLError as exc:

        raise RuntimeError(
            f"Cloudflare Embedding connection error: "
            f"{exc.reason}"
        )

    except json.JSONDecodeError as exc:

        raise RuntimeError(
            f"Invalid JSON from Cloudflare: {exc}"
        )

    if not isinstance(result, dict):
        raise RuntimeError(
            "Invalid Cloudflare API response"
        )

    if result.get("success") is False:
        raise RuntimeError(
            "Cloudflare API returned errors: "
            + json.dumps(
                result.get("errors", []),
                ensure_ascii=False
            )
        )

    result_data = result.get("result")

    if not isinstance(result_data, dict):
        raise RuntimeError(
            "Cloudflare response missing result object: "
            + json.dumps(result, ensure_ascii=False)[:1500]
        )

    data = result_data.get("data")

    if not isinstance(data, list) or not data:
        raise RuntimeError(
            "Cloudflare returned empty embedding data"
        )

    embedding = np.asarray(
        data[0],
        dtype=np.float32
    )

    if embedding.shape != (EXPECTED_DIM,):
        raise RuntimeError(
            f"Invalid query embedding dimension: "
            f"{embedding.shape}; expected ({EXPECTED_DIM},)"
        )

    if not np.all(np.isfinite(embedding)):
        raise RuntimeError(
            "Query embedding contains NaN or Inf"
        )

    norm = np.linalg.norm(embedding)

    if norm == 0:
        raise RuntimeError(
            "Query embedding has zero norm"
        )

    embedding /= norm

    return embedding


# ============================================================
# VECTOR SEARCH
# ============================================================

def search(query, top_k=DEFAULT_TOP_K):

    vectors, chunks = load_database()

    query_vector = create_query_embedding(query)

    scores = np.empty(
        vectors.shape[0],
        dtype=np.float32
    )

    block_size = 4096

    for start in range(0, vectors.shape[0], block_size):

        end = min(
            start + block_size,
            vectors.shape[0]
        )

        block = np.asarray(
            vectors[start:end],
            dtype=np.float32
        )

        scores[start:end] = block @ query_vector

    top_indices = np.argsort(
        scores
    )[-top_k:][::-1]

    matches = []

    for index in top_indices:

        item = chunks[int(index)]

        similarity = float(scores[index])

        matches.append({
            "id": item["id"],
            "source": item.get("source"),
            "chunk": item.get("chunk"),
            "title": item.get("title"),
            "section": item.get("section"),
            "url": item.get("url"),
            "distance": float(1.0 - similarity),
            "similarity": similarity,
            "content": item["content"]
        })

    return matches


# ============================================================
# HTTP HANDLER
# ============================================================

class handler(BaseHTTPRequestHandler):

    def send_json(self, status, payload):

        body = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(body))
        )

        self.end_headers()

        self.wfile.write(body)

    def do_GET(self):

        try:

            vectors, chunks = load_database()

            self.send_json(
                200,
                {
                    "status": "ok",
                    "embedding_model": EMBEDDING_MODEL,
                    "query_embedding_provider": "cloudflare_workers_ai",
                    "dimensions": EXPECTED_DIM,
                    "count": len(chunks),
                    "vectors_shape": list(vectors.shape),
                    "vectors_dtype": str(vectors.dtype),
                    "collection": "kubernetes_docs_qwen3_06b"
                }
            )

        except Exception as exc:

            print("RAG API GET error:", str(exc))

            self.send_json(
                500,
                {
                    "status": "error",
                    "message": str(exc)
                }
            )

    def do_POST(self):

        try:

            content_length = int(
                self.headers.get("Content-Length", 0)
            )

            if content_length <= 0 or content_length > 20000:
                return self.send_json(
                    400,
                    {"error": "Invalid request size"}
                )

            body = json.loads(
                self.rfile.read(content_length)
            )

            if not isinstance(body, dict):
                return self.send_json(
                    400,
                    {"error": "JSON object expected"}
                )

            query = str(
                body.get("query", "")
            ).strip()

            if not query:
                return self.send_json(
                    400,
                    {"error": "Query is required"}
                )

            if len(query) > 10000:
                return self.send_json(
                    400,
                    {"error": "Query is too long"}
                )

            top_k = int(
                body.get("top_k", DEFAULT_TOP_K)
            )

            top_k = max(
                1,
                min(top_k, MAX_TOP_K)
            )

            matches = search(
                query,
                top_k
            )

            vectors, chunks = load_database()

            self.send_json(
                200,
                {
                    "status": "ok",
                    "embedding_model": EMBEDDING_MODEL,
                    "query_embedding_provider": "cloudflare_workers_ai",
                    "collection": "kubernetes_docs_qwen3_06b",
                    "collection_count": len(chunks),
                    "results_count": len(matches),
                    "matches": matches
                }
            )

        except Exception as exc:

            print("RAG API POST error:", str(exc))

            self.send_json(
                500,
                {
                    "status": "error",
                    "message": str(exc)
                }
            )
