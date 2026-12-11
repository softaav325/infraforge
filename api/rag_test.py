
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
