
import os
import json
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            api_key = (
                os.environ.get("openrouter_api_key")
                or os.environ.get("OPENROUTER_API_KEY")
            )

            if not api_key:
                raise RuntimeError("OpenRouter API key not configured")

            request = urllib.request.Request(
                "https://openrouter.ai/api/v1/embeddings/models",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                method="GET"
            )

            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))

            models = data.get("data", [])

            nomic_models = [
                {
                    "id": model.get("id"),
                    "name": model.get("name"),
                    "context_length": model.get("context_length")
                }
                for model in models
                if "nomic" in (
                    model.get("id", "") + " " + model.get("name", "")
                ).lower()
            ]

            result = {
                "status": "ok",
                "total_embedding_models": len(models),
                "nomic_found": len(nomic_models) > 0,
                "nomic_models": nomic_models,
                "available_models": [
                    {
                        "id": model.get("id"),
                        "name": model.get("name")
                    }
                    for model in models
                ]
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
