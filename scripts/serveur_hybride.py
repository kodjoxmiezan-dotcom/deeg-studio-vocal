"""Client d'un serveur Éboulé privé ; aucun basculement réseau automatique."""
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

LIMIT = 16 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def config():
    base = os.environ.get("EBOULE_WORKER_URL", "").rstrip("/")
    token = os.environ.get("EBOULE_WORKER_TOKEN", "")
    p = urlsplit(base)
    if (not p.hostname or p.username or p.password or p.query or p.fragment or
            p.scheme not in ("http", "https") or
            (p.scheme == "http" and p.hostname not in ("127.0.0.1", "::1", "localhost"))):
        raise ValueError("Configurez une URL HTTPS du serveur privé (HTTP seulement en boucle locale).")
    if len(token) < 32 or any(ord(c) < 33 or ord(c) > 126 for c in token):
        raise ValueError("Configurez un jeton serveur privé d'au moins 32 caractères.")
    return base, token


def request(route, payload=None, consent=False):
    if not consent:
        raise ValueError("Autorisez explicitement la connexion au serveur distant.")
    if route not in ("/health", "/image"):
        raise ValueError("Opération distante non autorisée.")
    base, token = config()
    req = Request(base+route, data=json.dumps(payload).encode() if payload is not None else None,
                  headers={"Authorization":"Bearer "+token, "Content-Type":"application/json"})
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=15 if payload is None else 240) as res:
        data = res.read(LIMIT+1)
        if len(data) > LIMIT:
            raise ValueError("Réponse serveur trop volumineuse.")
        return data, res.headers.get_content_type()


def health(consent=False):
    data, kind = request("/health", consent=consent)
    if kind != "application/json":
        raise ValueError("Réponse de diagnostic invalide.")
    x = json.loads(data)
    if x.get("protocol") != 1:
        raise ValueError("Version du serveur incompatible.")
    return x


def image(prompt, seed, consent=False):
    import io
    from PIL import Image
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 500:
        raise ValueError("Description de 1 à 500 caractères requise.")
    data, kind = request("/image", {"prompt":prompt.strip(), "seed":int(seed)}, consent)
    if kind != "image/png":
        raise ValueError("Le serveur n'a pas retourné une image PNG.")
    with Image.open(io.BytesIO(data)) as im:
        if im.format != "PNG" or max(im.size) > 2048:
            raise ValueError("Image distante invalide.")
        im.load()
        return im.copy()
