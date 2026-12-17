"""Bounded local review and correction for an already rendered creative mission.
No automatic approval, no rerender of music, no repeat of uncertain submissions.
"""
import math
from pathlib import Path
import conseil_qualite as quality
import revision_ciblee as revision
import projets_montage as pm
import cinema_agents as cinema

MAX_CORRECTIONS=2

def visual_flags(report):
    v=report.get("vision",{})
    if v.get("state")!="avis_indicatif":return None
    x=v["result"]
    return {k for k in ("continuite","tenues","coherence") if x.get(k)=="a_verifier"}

def comparable(before,after):
    old=visual_flags(before);new=visual_flags(after)
    # Inobservable is not improvement. An improvement is only an advisory judgement.
    if not old or new is None or not new<old:return False
    x=after["vision"]["result"]
    return all(x[k] in ("coherente","coherentes") for k in old-new) and not any(
        x[k] in ("inobservable","inobservables") for k in ("continuite","tenues","coherence"))

def review(rec,plan,images,clips,original,stage,generate):
    opts=rec.get("quality") or {}
    model=opts.get("model","")
    if not model:return original
    def inspect(path,brief):
        result,_=quality.inspect_video(path,model,brief[:2000],True)
        return result
    original_sha=stage(rec,"qualite-original-empreinte",lambda:pm.digest(original))
    if pm.digest(original)!=original_sha:raise ValueError("Version originale modifiée.")
    stage(rec,"qualite-original",lambda:inspect(original,rec["brief"]))
    if not opts.get("repair") or not rec["spec"]["video"]:
        rec["quality_summary"]={"original":original,"propose":original,"original_sha256":original_sha,"proposed_sha256":original_sha,"attempted":0,"limit":0,"state":"validation_humaine_requise"}
        return original
    count=rec["count"];total=rec["duration"]
    # Review the generated shots separately. They can intentionally have no audio.
    briefs=[(rec["brief"][:650]+"\nContinuité : "+plan["continuity"][:500]+
             "\nImage : "+s["image"][:350]+"\nMouvement prévu : "+s["motion"][:350]) for s in plan["scenes"]]
    reports=[]
    for i,asset in enumerate(clips):
        reports.append(stage(rec,f"qualite-plan-{i}",lambda i=i,asset=asset:inspect(pm.resolve_asset(asset),briefs[i])))
    selected=[i for i,r in enumerate(reports) if visual_flags(r) and
              r["vision"]["result"]["correction"].strip()][:MAX_CORRECTIONS]
    current=original
    for i in selected:
        begin=i*total*25//count;end=(i+1)*total*25//count
        secs=math.ceil((end-begin)/25)
        feedback=reports[i]["vision"]["result"]["correction"]
        motion=(plan["scenes"][i]["motion"][:1000]+"\nPreserve the reference person and clothing. Visual correction: "+feedback)[:1800]
        # generate() persists the job ID before polling and raises Pending on timeout.
        # Never catch a submission failure here or silently issue a second generation.
        asset=stage(rec,f"correction-generation-{i}",lambda:generate(rec,f"correction-video-{i}",
                    rec["spec"]["video"],motion,"",900+i,secs,pm.resolve_asset(images[i])))
        candidate=pm.resolve_asset(asset)
        def assess():
            try:
                cinema.check_clip(candidate,(end-begin)/25)
                return inspect(candidate,briefs[i])
            except (ValueError,OSError,KeyError,TypeError) as exc:
                return {"vision":{"state":"non_confirme"},"error":str(exc)[:200]}
        verdict=stage(rec,f"correction-avis-{i}",assess)
        if not comparable(reports[i],verdict):
            stage(rec,f"correction-decision-{i}",lambda:{"state":"original_conserve","reason":"amelioration non confirmee"})
            continue
        def edit():
            try:
                path,report,_=revision.replace(current,candidate,begin/25,end/25,True)
                return {"state":"candidate_retenue","path":path,"sha256":pm.digest(path),"report":report}
            except (ValueError,OSError,KeyError,TypeError) as exc:
                return {"state":"original_conserve","reason":str(exc)[:200]}
        decision=stage(rec,f"correction-decision-{i}",edit)
        if decision["state"]=="candidate_retenue":
            if pm.digest(decision["path"])!=decision["sha256"]:raise ValueError("Version corrigée modifiée.")
            current=decision["path"]
    stage(rec,"qualite-finale",lambda:inspect(current,rec["brief"]))
    rec["quality_summary"]={"original":original,"propose":current,"attempted":len(selected),
        "limit":MAX_CORRECTIONS,"original_sha256":original_sha,"proposed_sha256":pm.digest(current),"state":"validation_humaine_requise",
        "note":"Les avis visuels sur cinq images sont indicatifs ; ni danse ni lèvres ni identité certifiées."}
    return current
