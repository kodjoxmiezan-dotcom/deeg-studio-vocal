"""Indicateur indépendant de concordance entre paroles prévues et audio transcrit.
La transcription du chant est imparfaite ; le score ne prouve pas la fidélité vocale.
"""
import re
import unicodedata
from pathlib import Path
import transcription as t


def tokens(text):
    text=re.sub(r"\[[^\]\n]{1,100}\]"," ",text)
    text=unicodedata.normalize("NFKC",text).casefold()
    return re.findall(r"[^\W_]+",text,flags=re.UNICODE)


def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]


def compare(expected,heard):
    a,b=tokens(expected),tokens(heard)
    if not a or len(a)>2000 or len(b)>4000:
        raise ValueError("Paroles de référence absentes ou trop longues.")
    edits=distance(a,b)
    return {"mots_reference":len(a),"mots_transcrits":len(b),
            "distance":edits,"wer_indicatif":round(edits/len(a),4),
            "note":"Indicateur lexical du chant ; répétitions, accent, musique et ASR peuvent modifier ce score. Pas de preuve de timbre ou de synchronisation labiale."}


def review(audio,expected,model):
    _,srt,txt,_=t.transcribe(audio,model,"Automatique","Automatique")
    result=compare(expected,Path(txt).read_text(encoding="utf8"))
    result["transcription"]=txt
    result["srt"]=srt
    return result
