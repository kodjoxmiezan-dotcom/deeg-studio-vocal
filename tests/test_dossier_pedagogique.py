import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import dossier_pedagogique as d
import documents_pedagogiques as docs
from test_scenarisation_pedagogique import project

def test_dossier(project,tmp_path):
    key,_=project
    source=tmp_path/"reference.txt";source.write_text("Une référence pédagogique.",encoding="utf8")
    with pytest.raises(ValueError):d.add(key,[source],d.ROLES[0],"",False)
    batch=d.add(key,[source],d.ROLES[0],"Pour la préparation",True)
    rows=d.inventory(key)
    assert rows[0]["reference"]==batch+"/1"
    assert d.inspect_text(key,batch+"/1",True)=="Une référence pédagogique."
    assert d.status(key)["rows"][2][1]=="1"
    Path(d.retrieve(key,batch+"/1")).write_text("modifié",encoding="utf8")
    with pytest.raises(ValueError):d.inventory(key)

def test_documents(project):
    from docx import Document
    from pypdf import PdfReader
    key,_=project
    with pytest.raises(ValueError):docs.documents(key,False)
    word,pdf=docs.documents(key,True)
    assert Path(word).is_file() and Path(pdf).is_file()
    text="\n".join(p.text for p in Document(word).paragraphs)
    assert "Déroulement de la séance" in text and "Que signifie se connaître ?" in text
    content="\n".join(x.extract_text() for x in PdfReader(pdf).pages)
    assert "Déroulement de la séance" in content and "Que signifie se connaître ?" in content
