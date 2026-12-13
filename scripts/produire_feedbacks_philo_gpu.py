"""Studio Vocal Éboulé — feedbacks V3. Private corpus and authorized reference stay on Drive."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile, time
from pathlib import Path

PROFILE = dict(engine="Chatterbox Multilingual V3", model_commit="5de7a54aa4e5e2baadb0182dde554908b48b85c2", voice="B_institutionnel", speed=0.85, cfg_weight=0.30, exaggeration=0.26, temperature=0.68, repetition_penalty=1.16, filter="atempo=0.850,highpass=f=65,loudnorm=I=-18:TP=-2.5:LRA=11", bitrate="64k", sample_rate=24000, revision=1)
def sha(b): return hashlib.sha256(b).hexdigest()
def atomic_json(p, x):
    tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(tmp,p)
def cmd(*args):
    subprocess.run(list(map(str,args)),check=True,stdout=subprocess.DEVNULL)
def duration(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]))
def load(p):
    d=json.loads(p.read_text(encoding="utf-8"))
    rows=d["boards"]
    assert [r["id"] for r in rows]==[f"F{i:03d}" for i in range(1,401)]
    assert sum(len(r["references"]) for r in rows)==720
    ids=[]
    for r in rows:
        assert r["segments"] and all(s["text"].strip() for s in r["segments"])
        ids.extend(s["id"] for s in r["segments"])
    assert len(ids)==len(set(ids))
    return d
def signature(text,refhash):
    return sha(json.dumps([PROFILE,refhash,text],sort_keys=True,ensure_ascii=False).encode())
def valid(p,rec,sig):
    try:
        return rec.get("signature")==sig and p.is_file() and rec.get("sha256")==sha(p.read_bytes()) and rec.get("duration_s",0)>0
    except OSError:
        return False
def chunks(text, limit=180):
    words=text.split()
    out=[]; acc=""
    for word in words:
        if acc and len(acc)+len(word)+1>limit: out.append(acc); acc=""
        acc=(acc+" "+word).strip()
    if acc: out.append(acc)
    return out
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path);p.add_argument("--start",type=int,default=1);p.add_argument("--end",type=int,default=5)
    p.add_argument("--check",action="store_true");p.add_argument("--autorisation",action="store_true")
    a=p.parse_args();d=load(a.manifest);rows=d["boards"]; refhash=d["reference_sha256"]
    assert 1<=a.start<=a.end<=400
    a.out.mkdir(parents=True,exist_ok=True)
    cache=a.out/"cache"; cache.mkdir(exist_ok=True)
    boards=a.out/"tableaux";boards.mkdir(exist_ok=True)
    report=a.out/"production.json"; hist=json.loads(report.read_text()) if report.exists() else {}
    total=sum(len(r["segments"]) for r in rows)
    def audit():
        complete=0; done=0
        for r in rows:
            n=0
            for s in r["segments"]:
                sig=signature(s["text"],refhash)
                if valid(cache/(sig+".mp3"),hist.get(sig,{}),sig): n+=1
            done+=n
            if n==len(r["segments"]): complete+=1
        result=dict(tableaux_segments_complets=complete,tableaux_total=400,segments_valides=done,segments_total=total,validation_auditive="à effectuer")
        atomic_json(a.out/"bilan.json",result); print(json.dumps(result,ensure_ascii=False),flush=True)
    if a.check: audit();return
    if not a.autorisation or a.reference is None: raise SystemExit("Référence autorisée et --autorisation nécessaires.")
    if sha(a.reference.read_bytes())!=refhash: raise SystemExit("Le WAV ne correspond pas à la référence B validée (9,40 s).")
    if not all(shutil.which(x) for x in ("ffmpeg","ffprobe")):raise SystemExit("FFmpeg requis.")
    import torch,torchaudio
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS as C
    if not torch.cuda.is_available():raise SystemExit("GPU CUDA requis : pas de repli CPU.")
    from assembler_feedbacks_philo import assemble
    model=None; start=time.monotonic()
    # All durations are measured; estimate only from newly synthesized segments.
    pending={signature(s["text"],refhash) for r in rows[a.start-1:a.end] for s in r["segments"]}
    pending={sig for sig in pending if not valid(cache/(sig+".mp3"),hist.get(sig,{}),sig)}
    planned=len(pending); synth_times=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td);ref=tmp/"ref.wav";shutil.copyfile(a.reference,ref)
        for r in rows[a.start-1:a.end]:
            t0=time.monotonic(); timeline=[];elapsed=0.
            for s in r["segments"]:
                sig=signature(s["text"],refhash); dst=cache/(sig+".mp3");rec=hist.get(sig,{})
                if not valid(dst,rec,sig):
                    if model is None:
                        model=C.from_pretrained(device="cuda",t3_model="v3")
                        model.prepare_conditionals(str(ref),exaggeration=.26)
                    synth_start=time.monotonic()
                    clips=[]
                    for j,part in enumerate(chunks(s["text"])):
                        torch.manual_seed(int(sig[:8],16)+j)
                        with torch.inference_mode():
                            wav=model.generate(part,language_id="fr",cfg_weight=.30,exaggeration=.26,temperature=.68,repetition_penalty=1.16).detach().cpu().flatten()
                        if not torch.isfinite(wav).all() or wav.numel()==0 or wav.abs().max().item()<0.0001: raise ValueError("Audio vide/invalide "+s["id"])
                        if j:clips.append(torch.zeros(round(model.sr*.12),dtype=wav.dtype))
                        clips.append(wav)
                    raw=tmp/"raw.wav";mp3=tmp/"clip.mp3"
                    torchaudio.save(str(raw),torch.cat(clips).unsqueeze(0),model.sr)
                    cmd("ffmpeg","-v","error","-y","-i",raw,"-af",PROFILE["filter"],"-ac","1","-ar","24000","-b:a","64k",mp3)
                    sec=duration(mp3)
                    if not 0.1<sec<240: raise ValueError("Durée anormale "+s["id"])
                    cmd("ffmpeg","-v","error","-xerror","-i",mp3,"-f","null","-")
                    part=dst.with_suffix(".tmp");shutil.copyfile(mp3,part);os.replace(part,dst)
                    rec=dict(signature=sig,sha256=sha(dst.read_bytes()),duration_s=sec,validation_auditive=False)
                    hist[sig]=rec;atomic_json(report,hist)
                    synth_times.append(time.monotonic()-synth_start)
                    pending.discard(sig)
                else: sec=rec["duration_s"]
                timeline.append(dict(id=s["id"],kind=s["kind"],text=s["text"],audio="../cache/"+dst.name,start_s=round(elapsed,3),duration_s=sec,visual_index=s["visual_index"]))
                elapsed+=sec
                print(r["id"],s["id"],round(sec,2),"s",flush=True)
            # Segment playlist is the timing authority; do not speed up speech to fit old duration.
            atomic_json(boards/(r["id"]+".json"),dict(id=r["id"],question=r["question"],original_duration_s=r["duration"],audio_duration_s=round(elapsed,3),segments=timeline,validation_auditive=False))
            assemble(a.out, r["id"])
            eta=round(sum(synth_times)/len(synth_times)*len(pending)) if synth_times else None
            progress=dict(dernier_tableau=r["id"],mp3_presents=len(list((a.out/"MP3_tableaux").glob("F*.mp3"))),total_tableaux=400,nouvelles_syntheses=len(synth_times),syntheses_initialement_manquantes=planned,syntheses_restantes=len(pending),eta_synthese_estimee_s=eta,calcul_tableau_s=round(time.monotonic()-t0,1),audio_tableau_s=round(elapsed,1))
            atomic_json(a.out/"progression.json",progress)
            print("TABLEAU TERMINÉ",json.dumps(progress,ensure_ascii=False),flush=True)
        audit()
    print("Temps de session",round(time.monotonic()-start,1),"s",flush=True)
if __name__=="__main__":main()
