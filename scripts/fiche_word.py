"""Remplir un véritable canevas DOCX annoté sans reconstruire ses tableaux.
Le document source reste intact ; aucune macro, relation externe ou objet incorporé.
"""
import json
import re
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
import creation as c
import studio_pedagogique as p
import scenarisation_pedagogique as s
import projets_montage as pm
import comfy_studio as storage

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS={"w":W}
MARK=re.compile(r"\[\[([A-Z0-9]+)\]\]")
XMLSPACE="{http://www.w3.org/XML/1998/namespace}space"

def parse(raw):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("XML avec DTD ou entité interdit.")
    return E.fromstring(raw,parser=E.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))

def values(r):
    out={"TITRE":r["title"],"DISCIPLINE":r["discipline"],"NIVEAU":r["level"]}
    out.update({f"R{i}":v["contenu"] for i,v in enumerate(r["approved"]["rubriques"],1)})
    return out

def mapping(key):
    r=s.approved(key)
    return [[f"[[R{i}]]",v["rubrique"]] for i,v in enumerate(r["approved"]["rubriques"],1)]

def fill(key,annotated,consent):
    if consent is not True:raise ValueError("Confirmez le canevas annoté et la fiche approuvée.")
    r=s.approved(key);data=values(r)
    if annotated:
        src=Path(annotated).resolve(strict=True)
    else:
        entry=next(v for v in r["sources"] if v["role"]=="modele")
        src=p.folder(key)/entry["file"]
    if src.suffix.lower()!=".docx" or not src.is_file() or not 0<src.stat().st_size<=25*1024**2:
        raise ValueError("Canevas Word DOCX de 25 Mio maximum requis.")
    original_sha=pm.digest(src)
    with ZipFile(src) as z:
        infos=z.infolist();names=[v.filename for v in infos]
        if len(infos)>1000 or len(names)!=len(set(names)) or sum(v.file_size for v in infos)>100*1024**2:
            raise ValueError("Archive Word trop volumineuse ou ambiguë.")
        for info in infos:
            name=info.filename;parts=PurePosixPath(name).parts
            if name.startswith("/") or "\\" in name or ".." in parts or ":" in name or info.flag_bits&1:
                raise ValueError("Archive Word non conforme.")
            if any(v in name.lower() for v in ("vbaproject","activex","embeddings/","afchunk","customxml/")):
                raise ValueError("Macros, objets incorporés et contenu actif interdits.")
            if name.endswith(".rels"):
                root=parse(z.read(info))
                for rel in root:
                    if rel.get("TargetMode","").lower()=="external":raise ValueError("Relations externes non autorisées dans le canevas.")
        if not {"[Content_Types].xml","word/document.xml","_rels/.rels"}<=set(names):raise ValueError("DOCX incomplet.")
        if b"macroenabled" in z.read("[Content_Types].xml").lower():raise ValueError("Document macro non autorisé.")
        doc=parse(z.read("word/document.xml"))
        if doc.xpath("//w:altChunk | //w:object | //w:instrText | //w:fldSimple",namespaces=NS):
            raise ValueError("Champs automatiques et objets actifs non pris en charge.")
        found=[]
        for para in doc.xpath("//w:p",namespaces=NS):
            nodes=para.xpath(".//w:t",namespaces=NS)
            # A marker must occupy a complete text node, never span runs.
            for n in nodes:
                raw=n.text or ""
                if "[[" not in raw and "]]" not in raw:continue
                match=MARK.fullmatch(raw)
                if not match or match.group(1) not in data:raise ValueError("Marqueur invalide : placez chaque marqueur seul dans un texte Word.")
                found.append((match.group(1),n))
            if len(MARK.findall("".join(n.text or "" for n in nodes)))!=sum(bool(MARK.fullmatch(n.text or "")) for n in nodes):
                raise ValueError("Marqueur coupé entre plusieurs styles Word.")
        actual=[k for k,n in found if k.startswith("R")]
        expected=[f"R{i}" for i in range(1,len(r["approved"]["rubriques"])+1)]
        if actual!=expected:raise ValueError("Insérez chaque marqueur de rubrique une fois, dans l'ordre validé.")
        for k,n in found:
            lines=data[k].replace("\r\n","\n").replace("\r","\n").split("\n")
            n.text=lines[0];n.set(XMLSPACE,"preserve")
            parent=n.getparent();index=parent.index(n)+1
            if parent.tag!="{"+W+"}r":raise ValueError("Marqueur hors texte Word.")
            for line in lines[1:]:
                br=E.Element("{"+W+"}br");t=E.Element("{"+W+"}t");t.text=line;t.set(XMLSPACE,"preserve")
                parent.insert(index,br);parent.insert(index+1,t);index+=2
        output=c.destination("fiche-pedagogique-modele","docx")
        try:
            with ZipFile(output,"x",compression=ZIP_DEFLATED) as out:
                for info in infos:
                    content=E.tostring(doc,encoding="UTF-8",xml_declaration=True,standalone=True) if info.filename=="word/document.xml" else z.read(info)
                    out.writestr(info.filename,content)
            if pm.digest(src)!=original_sha:raise ValueError("Canevas modifié pendant la production.")
            report={"project":key,"fiche_sha256":s.fingerprint(r),"modele_sha256":original_sha,
                    "output_sha256":pm.digest(output),"rubriques_remplies":actual,"state":"a_verifier_visuellement",
                    "note":"Structure, styles et tableaux du canevas conservés ; pagination et débordements à vérifier dans Word."}
            proof=c.destination("fiche-pedagogique-conformite","json");storage.write_json(proof,report)
            return str(output),report,str(proof)
        except BaseException:
            output.unlink(missing_ok=True);raise
