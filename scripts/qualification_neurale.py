"""Qualification CPU reproductible de deux moteurs réellement installés.

Aucun téléchargement dans ce module. La CI prépare des modèles publics
épinglés, aucun échantillon personnel, puis exécute le même code que le studio.
"""
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
import re
import time
import unicodedata
import wave
import creation as c
import transcription as tr

PHRASE="Bonjour à tous. Nous apprenons à lire et à écrire. Le soleil brille dans le ciel."
VOICE="fr_FR-tom-medium"
WHISPER_REV="d90ca5fe260221311c53c58e660288d3deb8d356"
PIPER_REV="d5de91c972ba5a13cea0e77a63fda1623faac2c1"

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def piper_model():
    p=c.OUT.parent/".modeles"/"piper"/(VOICE+".onnx")
    if not (p.is_file() and p.with_suffix(".onnx.json").is_file()):
        raise ValueError("Voix synthétique Piper locale incomplète.")
    return p

def piper_speak(text, consent):
    if consent is not True:
        raise ValueError("Autorisez cet essai local.")
    if not isinstance(text,str) or not 1<=len(text.strip())<=500:
        raise ValueError("Texte de 1 à 500 caractères.")
    path=piper_model()
    try:
        from piper import PiperVoice
    except ImportError:
        from piper_tts import PiperVoice
    voice=PiperVoice.load(str(path),use_cuda=False)
    target=c.destination("qualification-piper","wav")
    try:
        with wave.open(str(target),"wb") as stream:
            voice.synthesize_wav(text,stream)
        with wave.open(str(target),"rb") as stream:
            frames=stream.getnframes()
            duration=frames/stream.getframerate()
            if not 1<=duration<=120 or stream.getsampwidth()!=2:
                raise ValueError("Audio de qualification invalide.")
            import numpy as np
            samples=np.frombuffer(stream.readframes(frames),dtype="<i2").astype(float)
            rms=float(np.sqrt(np.mean(samples**2)))
            if rms<100:
                raise ValueError("Audio synthétique silencieux.")
        return str(target),{"modele":VOICE,"version":version("piper-tts"),"modele_sha256":sha(path),
                           "duree_secondes":round(duration,3),"rms_pcm":round(rms,2)}
    except BaseException:
        target.unlink(missing_ok=True)
        raise

def words(text):
    text=unicodedata.normalize("NFKD",text.lower())
    text="".join(x for x in text if not unicodedata.combining(x))
    return set(re.findall(r"[a-z]+",text))

def whisper_sample(source,model="tiny",consent=False):
    if consent is not True:
        raise ValueError("Autorisez cet essai local.")
    _,srt,txt,_=tr.transcribe(source,model,"CPU","Français")
    result=Path(txt).read_text(encoding="utf8")
    expected={"bonjour","apprenons","lire","ecrire","soleil","ciel"}
    recognized=words(result)&expected
    if len(recognized)<4:
        raise ValueError("Transcription insuffisante sur la phrase de référence.")
    return srt,{"modele":model,"version":version("faster-whisper"),
                "modele_sha256":sha(tr.model_path(model)/"model.bin"),
                "mots_reperes":sorted(recognized),"minimum":4,"transcription_sha256":sha(txt),
                "note":"Reconnaissance sur phrase synthétique française ; pas un test de voix africaine réelle."}

def main():
    start=time.monotonic()
    evidence={}
    audio,details=piper_speak(PHRASE,True)
    evidence["piper"]={"etat":"sortie_produite","sha256":sha(audio),**details}
    target=c.destination("qualification-neurale","json")
    target.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf8")
    subtitle,details=whisper_sample(audio,consent=True)
    evidence["whisper"]={"etat":"sortie_produite","sha256":sha(subtitle),**details}
    evidence["secondes"]=round(time.monotonic()-start,2)
    target.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(evidence,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
