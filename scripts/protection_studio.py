"""Protection locale par un seul mot de passe personnel, aucun secret dans Git."""
import hashlib
import hmac
import json
import secrets
from pathlib import Path

ROUNDS=600_000
def location():
    return Path(__file__).resolve().parents[1]/".studio-auth.json"

def write_password(path,password):
    if not isinstance(password,str) or not 10<=len(password)<=128:
        raise ValueError("Mot de passe de 10 à 128 caractères.")
    salt=secrets.token_bytes(32)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode("utf8"),salt,ROUNDS)
    with Path(path).open("x",encoding="utf8") as out:
        json.dump({"version":1,"salt":salt.hex(),"digest":digest.hex(),"rounds":ROUNDS},out)

def verify(path,password):
    try:
        if not isinstance(password,str) or len(password)>128:return False
        r=json.loads(Path(path).read_text(encoding="utf8"))
        if r["version"]!=1 or r["rounds"]!=ROUNDS:return False
        salt=bytes.fromhex(r["salt"]);digest=bytes.fromhex(r["digest"])
        if len(salt)!=32 or len(digest)!=32:return False
        return hmac.compare_digest(digest,hashlib.pbkdf2_hmac("sha256",password.encode("utf8"),salt,ROUNDS))
    except (ValueError,OSError,KeyError,TypeError):return False

def authenticate(username,password):
    return username=="studio" and verify(location(),password)
