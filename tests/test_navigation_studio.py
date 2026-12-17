import ast
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"clients/installateur"))
import navigation_studio as nav
import pack_payload
import setup_studio

def test_routes_cover_every_workshop():
    files=[ROOT/"scripts"/n for n in ("interface_studio.py","atelier_montage.py","ateliers.py")]
    files+=list((ROOT/"scripts").glob("panneau_*.py"))
    ids=set()
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf8"))):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="Tab":
                for kw in node.keywords:
                    if kw.arg=="id" and isinstance(kw.value,ast.Constant):ids.add(kw.value.value)
    routes=[v for rows in nav.GROUPS.values() for _,v in rows]
    assert len(routes)==len(set(routes))
    assert set(routes)==ids,(set(routes)-ids,ids-set(routes))
    assert all(card[1] in routes for card in nav.CARDS)

def test_clean_package(tmp_path):
    archive=tmp_path/"studio.zip"
    manifest=pack_payload.build(archive,legacy=False)
    assert "podcasts/exemple_dialogue.txt" in manifest
    dest=setup_studio.install(archive,tmp_path/"studio")
    assert (dest/"podcasts/exemple_dialogue.txt").is_file()
    assert not any(dest.glob("*.cmd"))
