"""Bounded local HTDemucs inference worker. PCM I/O avoids optional audio backends."""
import argparse
from pathlib import Path
import wave
import numpy as np

def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    if not (a.repo/"htdemucs.yaml").is_file() or not list(a.repo.glob("*.th")):
        raise ValueError("Poids et htdemucs.yaml locaux nécessaires.")
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    torch.set_num_threads(min(4,max(1,torch.get_num_threads())))
    with wave.open(str(a.source),"rb") as w:
        if w.getnchannels()!=2 or w.getsampwidth()!=2 or w.getframerate()!=44100 or not 0<w.getnframes()<=44100*600:
            raise ValueError("PCM stéréo 44,1 kHz de 10 minutes maximum requis.")
        pcm=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").reshape(-1,2)
    wav=torch.from_numpy(pcm.astype(np.float32).T.copy())/32768
    model=get_model("htdemucs",repo=a.repo)
    if model.samplerate!=44100 or model.audio_channels!=2 or "vocals" not in model.sources:
        raise ValueError("Modèle HTDemucs incompatible.")
    ref=wav.mean(0);mean=ref.mean();scale=ref.std().clamp_min(1e-6)
    with torch.inference_mode():
        sources=apply_model(model,((wav-mean)/scale)[None],device="cpu",shifts=0,
                            split=True,overlap=.25,progress=False,num_workers=0)[0]*scale+mean
    i=model.sources.index("vocals")
    voice=sources[i];instrumental=sources.sum(0)-voice
    if voice.shape!=wav.shape or instrumental.shape!=wav.shape or not torch.isfinite(sources).all():
        raise ValueError("Pistes non conformes.")
    # Common scale respects the relative level and avoids clipping.
    peak=max(1.,float(voice.abs().max()),float(instrumental.abs().max()))
    a.output.mkdir(parents=True,exist_ok=True)
    for name,tensor in (("vocals",voice),("no_vocals",instrumental)):
        data=(tensor.T.cpu().numpy()/peak*32767).round().astype("<i2")
        with wave.open(str(a.output/(name+".wav")),"wb") as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(44100);w.writeframes(data.tobytes())

if __name__=="__main__":main()
