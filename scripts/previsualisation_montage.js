// Lecteur local : l'horloge de la timeline est la seule référence.
const panel = element.querySelector(".montage-preview");
if (panel) {
    const title = node("strong", panel, "Prévisualisation directe");
    const canvas = node("canvas", panel, null);
    canvas.style.cssText="display:block;max-width:100%;max-height:360px;margin:8px auto;background:#112e33";
    const ctx = canvas.getContext("2d");
    const bar = node("div",panel,null,"tools");
    const play = button(bar,"Lire",()=>toggle());
    const cursor = node("input",bar,null);
    cursor.type="range";cursor.min=0;cursor.step=.04;cursor.value=0;cursor.style.flex="1";
    cursor.setAttribute("aria-label","Position de lecture");
    const timeLabel = node("span",bar,"0,00 s");
    const message = node("p",panel,"Aperçu interactif · le rendu MP4 fait foi pour les effets et le mixage.");
    const media = new Map(), sounds = new Map();
    let pos=0, running=false, last=0, snapshot=null, raf=0, total=0;
    function release(m){if(m.tagName!=="IMG"){m.pause();m.removeAttribute("src");m.load();}}
    function clean(map){for(const m of map.values())release(m);map.clear();}
    function toggle(){
        if(!data?.shots?.length)return;
        if(running){running=false;}else{if(pos>=total)pos=0;running=true;last=performance.now();}
        play.textContent=running?"Pause":"Lire";
        render();
    }
    cursor.oninput=()=>{pos=+cursor.value;last=performance.now();render();};
    function get(map,key,src,tag){
        if(!src)return null;
        let e=map.get(key);
        if(e && e.getAttribute("src")!==src){release(e);map.delete(key);e=null;}
        if(!e){
            e=document.createElement(tag);
            if(tag!=="img"){e.preload="auto";e.playsInline=true;}
            e.src=src;
            e.onerror=()=>{message.textContent="Un média n’est pas lisible dans ce navigateur. L’export FFmpeg reste disponible.";};
            map.set(key,e);
        }
        return e;
    }
    function syncAudio(e,t,gain,active,loop=false){
        if(!e)return;
        if(!active){e.pause();return;}
        if(e.readyState>=1 && Number.isFinite(e.duration)){
            if(loop && e.duration>0)t%=e.duration;
            else if(t>=e.duration){e.pause();return;}
            if(Math.abs(e.currentTime-t)>(running?.16:.04))e.currentTime=Math.max(0,t);
        }
        e.volume=Math.max(0,Math.min(1,gain));
        if(running && e.paused)e.play().catch(()=>{});
        if(!running)e.pause();
    }
    function frame(i, local, alpha, effect, fraction, clipGain, active, layer){
        const s=data.shots[i], m=source(s), meta=data.preview, w=canvas.width,h=canvas.height;
        if(!m)return;
        const video=Boolean(m.frames);
        const e=get(media, i+":"+s.id,meta.urls[s.id],video?"video":"img");
        if(!e)return;
        if(video)syncAudio(e,(s.start+Math.min(s.length-1,local))/25,clipGain,active);
        const iw=video?e.videoWidth:e.naturalWidth, ih=video?e.videoHeight:e.naturalHeight;
        if(!iw||!ih||(video&&e.readyState<2))return;
        ctx.save();
        ctx.globalAlpha=alpha;
        if(effect==="wipe"){ctx.beginPath();ctx.rect(w*(1-fraction),0,w*fraction,h);ctx.clip();}
        if(effect==="circle"){ctx.beginPath();ctx.arc(w/2,h/2,Math.hypot(w,h)/2*fraction,0,Math.PI*2);ctx.clip();}
        if(effect==="slide")ctx.translate(w*(1-fraction),0);
        const p=.5-.5*Math.cos(Math.PI*Math.min(1,local/Math.max(1,s.length-1)));
        const zoom=s.move==="in"?1+.16*p:s.move==="out"?1.16-.16*p:s.move==="still"?1:1.16;
        const x=s.move==="right"?p:s.move==="left"?1-p:.5;
        const y=s.move==="down"?p:s.move==="up"?1-p:.5;
        ctx.translate((1-zoom)*w*x,(1-zoom)*h*y);ctx.scale(zoom,zoom);
        ctx.fillStyle="#112e33";ctx.fillRect(0,0,w,h);
        if(!video){
            const cover=Math.max(w/iw,h/ih);
            ctx.save();ctx.filter="blur(18px) brightness(55%)";
            ctx.drawImage(e,(w-iw*cover)/2,(h-ih*cover)/2,iw*cover,ih*cover);
            ctx.restore();
        }
        const fit=Math.min(w/iw,h/ih);
        ctx.drawImage(e,(w-iw*fit)/2,(h-ih*fit)/2,iw*fit,ih*fit);
        ctx.restore();
    }
    function render(){
        const meta=data?.preview;
        if(!meta||!data.shots.length){
            running=false;play.textContent="Lire";play.disabled=true;
            clean(media);clean(sounds);ctx.clearRect(0,0,canvas.width,canvas.height);return;
        }
        play.disabled=false;
        if(snapshot!==data){snapshot=data;clean(media);clean(sounds);}
        const {times,t}=timing();
        total=Math.max(t/25,meta.minimum||0);pos=Math.min(pos,total);
        cursor.max=total;cursor.value=pos;timeLabel.textContent=label(pos*25)+" / "+label(total*25);
        const scale=Math.min(640/meta.size[0],480/meta.size[1]);
        const w=Math.round(meta.size[0]*scale),h=Math.round(meta.size[1]*scale);
        if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
        ctx.fillStyle="#112e33";ctx.fillRect(0,0,w,h);
        const f=Math.min(Math.max(0,t-1),pos*25);
        const active=times.map((a,i)=>i).filter(i=>f>=times[i].start&&f<times[i].start+data.shots[i].length);
        const keys=new Set(active.map(i=>i+":"+data.shots[i].id));
        for(const [key,e] of media)if(!keys.has(key)&&e.tagName==="VIDEO")e.pause();
        const i=active[0], j=active[1], cg=meta.cg/100, inClip=pos*25<t;
        if(i!==undefined){
            let p=j===undefined?0:(f-times[j].start)/Math.max(1,times[i].overlap);
            p=Math.max(0,Math.min(1,p));
            const effect=data.shots[i].effect;
            frame(i,f-times[i].start,1,"cut",0,cg*(1-p),inClip);
            if(j!==undefined){
                if(effect==="black"){
                    ctx.fillStyle="rgba(0,0,0,"+Math.min(1,p*2)+")";ctx.fillRect(0,0,w,h);
                    if(p>.5)frame(j,f-times[j].start,(p-.5)*2,"cut",0,cg*p,inClip);
                }else frame(j,f-times[j].start,effect==="fade"?p:1,effect,p,cg*p,inClip);
            }
        }
        syncAudio(get(sounds,"voice",meta.voice,"audio"),pos,meta.vg/100,true);
        const fade=Math.min(1.2,total/3), fadeIn=Math.min(.3,fade);
        const gain=meta.mg/100*Math.min(1,pos/Math.max(.001,fadeIn),(total-pos)/Math.max(.001,fade));
        syncAudio(get(sounds,"music",meta.music,"audio"),pos,gain,true,true);
        const lines=meta.cues.filter(c=>pos>=c[0]&&pos<c[1]).flatMap(c=>c[2].split("\n"));
        ctx.font="bold "+Math.max(14,Math.round(h*.045))+"px Arial";ctx.textAlign="center";
        ctx.lineWidth=3;ctx.strokeStyle="#000";ctx.fillStyle="#fff";
        lines.forEach((line,k)=>{const y=h*.92-(lines.length-1-k)*h*.055;ctx.strokeText(line,w/2,y,w*.94);ctx.fillText(line,w/2,y,w*.94);});
    }
    function tick(now){
        if(!element.isConnected){clean(media);clean(sounds);return;}
        if(running){pos+=(now-last)/1000;if(pos>=total){pos=total;running=false;play.textContent="Lire";}}
        last=now;render();raf=requestAnimationFrame(tick);
    }
    raf=requestAnimationFrame(tick);
}
