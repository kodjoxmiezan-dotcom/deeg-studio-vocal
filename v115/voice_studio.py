"""VoiceStudio local, speech only. Reuses authorized profiles from VoiceStudio."""
import http.client, io, json, re, wave, uuid
from pathlib import Path
from muse_studio import write_json,digest

RELEASES="https://github.com/debpalash/VoiceStudio/releases"
MAX_AUDIO=64*1024*1024

class VoiceStudio:
    def __init__(self,port=3900,key=""):
        self.port=int(port)
        if not 1<=self.port<=65535 or "\n" in key or "\r" in key:raise ValueError("Configuration VoiceStudio invalide.")
        self.key=key
    def request(self,path,payload=None):
        c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=10 if payload is None else 600)
        try:
            headers={"Content-Type":"application/json"}
            if self.key:headers["Authorization"]="Bearer "+self.key
            c.request("GET" if payload is None else "POST",path,body=None if payload is None else json.dumps(payload,ensure_ascii=False).encode(),headers=headers)
            r=c.getresponse()
            if r.status!=200:raise RuntimeError("VoiceStudio : HTTP "+str(r.status)+". Vérifiez le serveur, le profil et le modèle.")
            data=r.read(MAX_AUDIO+1)
            if not data or len(data)>MAX_AUDIO:raise RuntimeError("Réponse VoiceStudio vide ou trop volumineuse.")
            return data
        except OSError:raise RuntimeError("VoiceStudio local inaccessible. Ouvrez VoiceStudio et activez son API locale.") from None
        finally:c.close()
    def profiles(self):
        rows=json.loads(self.request("/v1/audio/voices"))["voices"]
        return {str(v["voice_id"]):str(v["name"]) for v in rows if v.get("type")=="profile"}
    def speak(self,text,voice,model,authorized=False):
        if not authorized:raise ValueError("Autorisation de la personne et licence du modèle requises.")
        if not text.strip() or len(text)>10000:raise ValueError("Texte vide ou trop long (10 000 caractères par piste).")
        if not voice or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}",model):raise ValueError("Profil et modèle local requis.")
        data=self.request("/v1/audio/speech",{"model":model,"voice":voice,"input":text,"language":"fr","response_format":"wav"})
        try:
            with wave.open(io.BytesIO(data),"rb") as w:
                if w.getnframes()<1 or w.getframerate()<1:raise ValueError("WAV vide.")
        except (wave.Error,EOFError):raise ValueError("VoiceStudio n'a pas retourné un WAV PCM valide.") from None
        return data
    def batch(self,texts,voice,model,folder,authorized=False,progress=lambda x:None):
        if not authorized:raise ValueError("Autorisation de la personne et licence du modèle requises.")
        texts=[t.strip() for t in texts if t.strip()]
        if not texts or len(texts)>2000 or any(len(t)>10000 for t in texts):raise ValueError("Lot invalide : 1 à 2 000 pistes, 10 000 caractères max chacune.")
        if voice not in self.profiles():raise ValueError("Le profil autorisé doit exister dans VoiceStudio.")
        folder=Path(folder)/("Voix-"+uuid.uuid4().hex[:10]);folder.mkdir(parents=True)
        manifest={"model":model,"voice_id":voice,"status":"running","tracks":[]}
        write_json(folder/"manifest.json",manifest)
        try:
            for i,text in enumerate(texts,1):
                progress(f"Piste {i}/{len(texts)}")
                wav=self.speak(text,voice,model,True)
                path=folder/f"{i:04d}.wav";temp=path.with_suffix(".part");temp.write_bytes(wav);temp.replace(path)
                manifest["tracks"].append({"file":path.name,"sha256":digest(path)})
                write_json(folder/"manifest.json",manifest)
            manifest["status"]="completed"
        except Exception:
            manifest["status"]="interrupted";write_json(folder/"manifest.json",manifest)
            raise RuntimeError("Lot interrompu. Les pistes terminées sont conservées dans "+str(folder)) from None
        write_json(folder/"manifest.json",manifest);return folder
