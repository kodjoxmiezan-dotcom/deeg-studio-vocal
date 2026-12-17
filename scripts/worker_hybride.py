"""Serveur privé de génération d'images, derrière un tunnel ou proxy TLS.
Lancement : python scripts/worker_hybride.py. Écoute en boucle locale uniquement.
Ne jamais exposer directement ce serveur HTTP à Internet.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import io
import json
import os
from pathlib import Path

import hybride

TOKEN = os.getenv("EBOULE_WORKER_TOKEN", "")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # ni prompts ni jetons dans les journaux HTTP

    def authorized(self):
        expected = ("Bearer " + TOKEN).encode()
        provided = self.headers.get("Authorization", "").encode()
        return len(TOKEN) >= 32 and hmac.compare_digest(provided, expected)

    def send_data(self, code, data, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def obj(self, code, value):
        self.send_data(code, json.dumps(value).encode())

    def do_GET(self):
        if not self.authorized():
            return self.obj(401, {"error":"unauthorized"})
        if self.path != "/health":
            return self.obj(404, {"error":"unknown"})
        import creation
        self.obj(200, {"protocol":1, "gpu":hybride.devices(),
                       "image_modele_installe":(creation.MODEL/"model_index.json").is_file()})

    def do_POST(self):
        if not self.authorized():
            return self.obj(401, {"error":"unauthorized"})
        if self.path != "/image":
            return self.obj(404, {"error":"unknown"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError("size")
            x = json.loads(self.rfile.read(size))
            prompt, seed = x["prompt"], x["seed"]
            if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 500:
                raise ValueError("prompt")
            if type(seed) is not int or not 0 <= seed <= 999999:
                raise ValueError("seed")
        except (ValueError, KeyError, TypeError):
            return self.obj(400, {"error":"invalid request"})
        try:
            import creation
            im = creation.generate_image(prompt, seed, "GPU local")
            out = io.BytesIO()
            im.save(out, format="PNG")
            self.send_data(200, out.getvalue(), "image/png")
        except Exception:
            self.obj(503, {"error":"GPU or model unavailable"})


if __name__ == "__main__":
    if len(TOKEN) < 32:
        raise SystemExit("EBOULE_WORKER_TOKEN (32 caractères minimum) requis.")
    HTTPServer(("127.0.0.1", int(os.getenv("EBOULE_WORKER_PORT", "7861"))), Handler).serve_forever()
