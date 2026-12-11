
import chromadb
from pathlib import Path
from http.server import BaseHTTPRequestHandler
import json
import shutil
import os

DB_SOURCE = Path(__file__).resolve().parent.parent / "rag" / "vector_db"
DB_RUNTIME = Path("/tmp/kubernetes_chroma_db")


def prepare_database():
    # Copy database from deployment to writable /tmp
    if not DB_RUNTIME.exists():
        shutil.copytree(DB_SOURCE, DB_RUNTIME)

    return DB_RUNTIME


class handler(BaseHTTPRequestHandler):

    def do_POST(self):
        try:
            db_path = prepare_database()

            client = chromadb.PersistentClient(path=str(db_path))
            collection = client.get_collection("kubernetes_docs")

            # Get one existing vector as a test query
            sample = collection.get(
                limit=1,
                include=["embeddings"]
            )

            if sample["embeddings"] is None or len(sample["embeddings"]) == 0:
                raise RuntimeError("No embeddings found in collection")

            query_embedding = sample["embeddings"][0].tolist()

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=5,
                include=["documents", "metadatas", "distances"]
            )

            matches = []

            for i in range(len(results["ids"][0])):
                matches.append({
                    "id": results["ids"][0][i],
                    "source": results["metadatas"][0][i].get("source"),
                    "chunk": results["metadatas"][0][i].get("chunk"),
                    "distance": results["distances"][0][i],
                    "preview": results["documents"][0][i][:500]
                })

            response = {
                "status": "ok",
                "collection_count": collection.count(),
                "results_count": len(matches),
                "matches": matches
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({"status": "error", "message": str(e)}).encode()
            )

    def do_GET(self):
        try:
            db_path = prepare_database()

            client = chromadb.PersistentClient(path=str(db_path))
            collection = client.get_collection("kubernetes_docs")

            result = {
                "status": "ok",
                "chromadb_version": chromadb.__version__,
                "collection": "kubernetes_docs",
                "count": collection.count(),
                "database_source": str(DB_SOURCE),
                "database_runtime": str(db_path),
                "database_exists": DB_SOURCE.exists(),
                "runtime_writable": os.access(db_path, os.W_OK)
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({
                    "status": "error",
                    "message": str(e)
                }).encode()
            )
