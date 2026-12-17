import json
import sys
from pathlib import Path
from zipfile import ZipFile
import pytest
from lxml import etree as E
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import fiche_word as w
import qualification_pedagogique as q
import scenarisation_pedagogique as s
import studio_pedagogique as p
import capsule_pedagogique as cap
from test_scenarisation_pedagogique import project

def test_word(project,tmp_path):
    key,_=project;src=tmp_path/"canevas.docx"
    xml=f'<w:document xmlns:w="{w.W}"><w:body><w:p><w:r><w:t>[[TITRE]]</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:rPr><w:b/></w:rPr><w:t>[[R1]]</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>[[R2]]</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:sectPr/></w:body></w:document>'
    def make(body,external=False):
        with ZipFile(src,"w") as z:
            z.writestr("word/document.xml",body)
            z.writestr("word/styles.xml",f'<w:styles xmlns:w="{w.W}"/>')
            z.writestr("[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr("_rels/.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            if external:z.writestr("word/_rels/document.xml.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="x" Target="https://example.com" TargetMode="External"/></Relationships>')
    make(xml);before=w.pm.digest(src)
    with pytest.raises(ValueError):w.fill(key,src,False)
    out,report,proof=w.fill(key,src,True)
    assert w.pm.digest(src)==before and Path(proof).is_file()
    assert report["rubriques_remplies"]==["R1","R2"]
    with ZipFile(out) as z:
        tree=E.fromstring(z.read("word/document.xml"))
        assert len(tree.xpath("//w:tbl",namespaces=w.NS))==1
        assert len(tree.xpath("//w:rPr/w:b",namespaces=w.NS))==1
        txt=tree.xpath("//w:t/text()",namespaces=w.NS)
        assert txt[1:]==[r["contenu"] for r in p.read(key)["approved"]["rubriques"]]
    make(xml.replace("[[R2]]","[[R1]]"))
    with pytest.raises(ValueError):w.fill(key,src,True)
    make(xml,True)
    with pytest.raises(ValueError):w.fill(key,src,True)

def test_qualification_and_ambience(project,tmp_path):
    key,_=project
    _,story=s.validate(key,s.prepare(key,"Enseignante","",125,3,True),True)
    film=tmp_path/"film.mp4"
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=green:s=160x90:r=25","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(film)])
    record={"project":key,"fiche_sha256":s.fingerprint(p.read(key)),"storyboard_sha256":q.pm.digest(story),"phase":1,"state":"a_valider","output_sha256":q.pm.digest(film),"seconds":1,"plans":[{"id":v["id"],"mode":"tableau_illustre" if v["kind"]!="parole" else "dialogue_cinema_valide"} for v in s.read_storyboard(key,story)["shots"] if v["phase"]==1]}
    report=tmp_path/"report.json";report.write_text(json.dumps(record),encoding="utf8")
    result,path=q.review(key,story,film,report,"",["Conforme"]*6,True)
    assert result["state"]=="support_illustre_a_distinguer" and Path(path).is_file()
    with pytest.raises(ValueError):q.review(key,story,film,report,"",["Non observable"]*6,True)
    result,_=q.review(key,story,film,report,"Gestes à examiner.",["Non observable"]*6,True)
    assert result["state"]=="revision_ou_reserves"
    source=tmp_path/"source.wav"
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","1",str(source)])
    target=tmp_path/"loop.wav";cap.audio_part(source,75,target,-30)
    assert abs(cap.cinema.probe(target,"audio")-3)<.05
