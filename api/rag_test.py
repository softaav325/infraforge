
import chromadb
from pathlib import Path
from http.server import BaseHTTPRequestHandler
import json

DB_PATH = Path(__file__).resolve().parent.parent / "rag" / "vector_db"

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            client = chromadb.PersistentClient(path=str(DB_PATH))
            collection = client.get_collection("kubernetes_docs")

            result = {
                "status": "ok",
                "chromadb_version": chromadb.__version__,
                "collection": "kubernetes_docs",
                "count": collection.count(),
                "database_path": str(DB_PATH)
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
                json.dumps({"status": "error", "message": str(e)}).encode()
            )
