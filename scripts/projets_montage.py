"""Versions locales immuables des montages et médias dédupliqués."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import tempfile
from uuid import uuid4
from urllib.parse import quote

import creation as c
import montage as m
import regie

ID = re.compile(r"[0-9a-f]{32}")
ASSET = re.compile(r"[0-9a-f]{64}\.[a-z0-9]{1,8}")
EXT = regie.CLIPS | {".png", ".jpg", ".jpeg", ".webp", ".wav", ".mp3",
                     ".m4a", ".aac", ".flac", ".srt"}


def root():
    return c.OUT.parent / "projets-montage"


def assets():
    return root() / "medias"


def checked(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Identifiant de projet invalide.")
    return value


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def store(path):
    src = Path(path).resolve(strict=True)
    ext = src.suffix.lower()
    if not src.is_file() or ext not in EXT:
        raise ValueError("Média non pris en charge.")
    folder = assets()
    folder.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as dest, src.open("rb") as f:
            tmp = Path(dest.name)
            for chunk in iter(lambda: f.read(1024*1024), b""):
                h.update(chunk)
                dest.write(chunk)
            dest.flush()
            os.fsync(dest.fileno())
        target = folder / (h.hexdigest() + ext)
        if target.is_file() and digest(target) == h.hexdigest():
            return target.name
        os.replace(tmp, target)
        return target.name
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def resolve_asset(key):
    if not isinstance(key, str) or not ASSET.fullmatch(key):
        raise ValueError("Référence média invalide.")
    target = assets() / key
    if not target.is_file() or target.is_symlink() or digest(target) != key.split(".")[0]:
        raise ValueError("Média manquant ou endommagé : " + key)
    return str(target.resolve())


def save(title, project, paths, voice, music, srt, raw, settings):
    title = " ".join((title or "").split())
    if not 1 <= len(title) <= 100:
        raise ValueError("Donnez un nom de 1 à 100 caractères au projet.")
    project = checked(project) if project else uuid4().hex
    version = uuid4().hex
    msize = settings["ratio"]
    if msize not in m.FORMATS:
        raise ValueError("Format invalide.")
    m.regie.plan_for(paths, raw, 0)
    data = json.loads(raw)
    by_id = {regie.ident(p): p for p in paths}
    records = []
    for item in data["media"]:
        path = by_id.get(item["id"])
        if path is None:
            raise ValueError("Une source de la timeline est absente.")
        records.append({"id": item["id"], "asset": store(path),
                        "name": str(item.get("name") or Path(path).name)[:255]})
    if any(s["id"] not in {r["id"] for r in records} for s in data["shots"]):
        raise ValueError("Source de plan non enregistrée.")
    manifest = dict(schema=1, project=project, version=version, title=title,
                    date=datetime.now(timezone.utc).isoformat(), media=records,
                    shots=data["shots"], settings=settings,
                    audio={k: store(p) if p else None for k,p in
                           (("voice",voice),("music",music),("srt",srt))})
    folder = root() / project
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / (version + ".part")
    try:
        with temp.open("x", encoding="utf8") as f:
            json.dump(manifest, f, ensure_ascii=False, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, folder / (version + ".json"))
    finally:
        temp.unlink(missing_ok=True)
    return project + "/" + version


def versions():
    found = []
    for p in root().glob("*/*.json"):
        if not ID.fullmatch(p.parent.name) or not ID.fullmatch(p.stem):
            continue
        try:
            x = json.loads(p.read_text(encoding="utf8"))
            if x["schema"] != 1 or x["project"] != p.parent.name or x["version"] != p.stem:
                continue
            found.append((x["date"], x["title"], x["project"] + "/" + x["version"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return [(title+" · "+date[:19].replace("T"," ")+" UTC · "+key[-6:], key)
            for date,title,key in sorted(found, reverse=True)]


def load(key):
    project, version = (key or "").split("/")
    p = root() / checked(project) / (checked(version) + ".json")
    x = json.loads(p.read_text(encoding="utf8"))
    if x["schema"] != 1 or x["project"] != project or x["version"] != version:
        raise ValueError("Version de projet invalide.")
    paths, media, ids = [], [], {}
    for item in x["media"]:
        path = resolve_asset(item["asset"])
        new_id = regie.ident(path)
        ids[item["id"]] = new_id
        if path not in paths:
            paths.append(path)
            record = regie.source(path, x["settings"]["default"])
            record["name"] = item["name"]
            media.append(record)
    shots = [dict(s, id=ids[s["id"]]) for s in x["shots"]]
    raw = json.dumps(dict(media=media, shots=shots), ensure_ascii=False)
    regie.plan_for(paths, raw, 0)
    audio = {k: resolve_asset(v) if v else None for k,v in x["audio"].items()}
    return x, paths, audio, raw


def url(path):
    return "/gradio_api/file=" + quote(Path(path).resolve().as_posix(), safe="/:") if path else None


def preview(raw, paths, voice, music, srt, settings):
    data = json.loads(raw or '{"media":[],"shots":[]}')
    text, end = m.captions(srt)
    cues = []
    if text:
        for block in text.strip().split("\n\n"):
            _, timing, *lines = block.splitlines()
            a,b = timing.split(" --> ")
            cues.append([m.seconds(a), m.seconds(b), "\n".join(lines)])
    data["preview"] = dict(urls={regie.ident(p):url(p) for p in paths},
                           voice=url(voice), music=url(music), cues=cues,
                           minimum=max(end, m.duration(voice) if voice else 0),
                           size=m.FORMATS[settings["ratio"]],
                           vg=settings["vg"], mg=settings["mg"], cg=settings["cg"])
    return json.dumps(data, ensure_ascii=False)
