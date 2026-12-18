"""Transcription locale de fichiers audio/vidéo avec Faster-Whisper."""
from pathlib import Path
import math
import os
import subprocess
import tempfile
import textwrap
import creation as c

MODES = ["Automatique", "CPU", "NVIDIA CUDA"]
MODELS = ("tiny", "base", "small", "medium", "large-v3", "large-v3-turbo")
LANGS = {"Français":"fr", "Anglais":"en", "Automatique":None}
MEDIA = {".mp3",".wav",".m4a",".aac",".flac",".ogg",".mp4",".mov",".mkv",".webm",".m4v"}
# The official multilingual Tiny/Base models use vocabulary.txt and may omit
# preprocessor_config.json (Faster-Whisper then uses the default extractor).
# Require the local tokenizer so the library never fetches one implicitly.
REQUIRED = ("model.bin","config.json","tokenizer.json")
VOCABULARIES = ("vocabulary.json","vocabulary.txt")


def model_path(name):
    if name not in MODELS:
        raise ValueError("Modèle inconnu.")
    path=c.OUT.parent/".modeles"/"whisper"/name
    if not all((path/f).is_file() for f in REQUIRED) or not any((path/f).is_file() for f in VOCABULARIES):
        raise ValueError("Modèle local incomplet : "+name+". Installez ses fichiers avant de transcrire.")
    return path


def installed():
    found=[]
    for name in MODELS:
        try:
            model_path(name)
            found.append(name)
        except ValueError:
            pass
    return found


def choose(mode):
    if mode not in MODES:
        raise ValueError("Moteur de transcription inconnu.")
    if mode=="CPU":
        return "cpu","int8"
    import ctranslate2
    try:
        count=ctranslate2.get_cuda_device_count()
        if count and "float16" in ctranslate2.get_supported_compute_types("cuda"):
            return "cuda","float16"
    except (RuntimeError,OSError):
        pass
    if mode=="NVIDIA CUDA":
        raise ValueError("CUDA indisponible pour CTranslate2.")
    return "cpu","int8"


def stamp(ms):
    h,rest=divmod(ms,3600000)
    m,rest=divmod(rest,60000)
    s,ms=divmod(rest,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def format_segments(segments):
    blocks=[]
    transcript=[]
    end=0
    for seg in segments:
        if not math.isfinite(seg.start) or not math.isfinite(seg.end):
            raise ValueError("Horodatage non valide.")
        text=" ".join(str(seg.text).split())
        if not text:
            continue
        start=max(end,round(seg.start*1000),0)
        finish=max(start+1,round(seg.end*1000))
        if finish>3600000:
            raise ValueError("Durée maximale : une heure.")
        lines="\n".join(textwrap.wrap(text,width=44,break_long_words=False,break_on_hyphens=False))
        blocks.append(f"{len(blocks)+1}\n{stamp(start)} --> {stamp(finish)}\n{lines}")
        transcript.append(text)
        end=finish
    if not blocks:
        raise ValueError("Aucune parole détectée.")
    return "\n\n".join(blocks)+"\n","\n".join(transcript)+"\n"


def run_model(path, model, device, compute, language):
    from faster_whisper import WhisperModel
    engine=WhisperModel(str(model),device=device,compute_type=compute,local_files_only=True)
    segments,info=engine.transcribe(str(path),language=language,beam_size=5,vad_filter=True)
    srt,text=format_segments(segments)
    return srt,text,info.language


def transcribe(source, model, mode, language):
    path=Path(source or "")
    if not path.is_file() or path.suffix.lower() not in MEDIA:
        raise ValueError("Sélectionnez un fichier audio ou vidéo local compatible.")
    if language not in LANGS:
        raise ValueError("Langue inconnue.")
    model=model_path(model)
    device,compute=choose(mode)
    # Normaliser en PCM local avec une liste de protocoles limitée ; jamais d'URL.
    with tempfile.TemporaryDirectory(prefix="eboule-whisper-") as folder:
        wav=Path(folder)/"audio.wav"
        try:
            subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
                "-i",str(path.resolve()),"-map","0:a:0","-t","3601","-ac","1","-ar","16000",
                "-c:a","pcm_s16le",str(wav)],check=True,capture_output=True,timeout=600)
        except (subprocess.SubprocessError,OSError) as exc:
            raise ValueError("Impossible de lire la piste audio locale.") from exc
        import wave
        with wave.open(str(wav)) as f:
            if f.getnframes()>f.getframerate()*3600:
                raise ValueError("Durée maximale : une heure.")
        try:
            srt,text,detected=run_model(wav,model,device,compute,LANGS[language])
        except (RuntimeError,OSError) as exc:
            if mode!="Automatique" or device!="cuda":
                raise ValueError("Le moteur de transcription n'a pas pu s'exécuter.") from exc
            device="cpu"
            srt,text,detected=run_model(wav,model,device,"int8",LANGS[language])
    target=c.destination("sous-titres","srt")
    txt=target.with_suffix(".txt")
    target.write_text(srt,encoding="utf8")
    txt.write_text(text,encoding="utf8")
    return f"Transcription terminée · {device} · langue {detected}. Vérifiez les mots et les horaires.",str(target),str(txt),srt
