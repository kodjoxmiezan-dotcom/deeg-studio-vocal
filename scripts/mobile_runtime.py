"""Start/stop the existing token-protected PWA server from the local desktop.
No forwarding, tunnel, public deployment, stored token or TLS bypass.
"""
import ipaddress
from pathlib import Path
from threading import Lock, Thread
import collaboration as share
import serveur_mobile

_lock = Lock()
_server = None
_thread = None

def start(mode, host, port, cert, key, consent):
    global _server, _thread
    if consent is not True:
        raise ValueError("Autorisez explicitement le démarrage du pilotage privé.")
    if int(port) != port or not 1024 <= int(port) <= 65535:
        raise ValueError("Port de 1024 à 65535 requis.")
    if mode == "local":
        host, cert, key = "127.0.0.1", None, None
    elif mode == "tls":
        try:
            ip = ipaddress.ip_address(host)
            if ip.version != 4 or ip.is_unspecified or ip.is_multicast or ip.is_loopback:
                raise ValueError()
        except ValueError:
            raise ValueError("Adresse IPv4 d'interface explicite requise, jamais 0.0.0.0.") from None
        if not cert or not key or not Path(cert).is_file() or not Path(key).is_file():
            raise ValueError("Certificat et clé TLS locaux requis.")
    else:
        raise ValueError("Mode inconnu.")
    with _lock:
        if _server is not None:
            raise ValueError("Arrêtez d'abord le serveur existant.")
        token = share.new_token()
        srv = serveur_mobile.server(host, int(port), token, cert, key)
        th = Thread(target=srv.serve_forever, daemon=True, name="eboule-private-pwa")
        try:
            th.start()
        except BaseException:
            srv.server_close()
            raise
        _server, _thread = srv, th
    scheme = "http" if mode == "local" else "https"
    return (f"{scheme}://{host}:{port}/", token,
            "Serveur démarré. Le certificat doit être reconnu par l'appareil en mode HTTPS.")

def stop():
    global _server, _thread
    with _lock:
        if _server is not None:
            _server.shutdown()
            _server.server_close()
            _thread.join(timeout=5)
            _server, _thread = None, None
    return "", "", "Pilotage arrêté ; l'ancien jeton est révoqué."
