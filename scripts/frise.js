// Les chemins restent côté serveur. La frise ne manipule que des identifiants.
const root = () => element.querySelector(".frise");
let saved = null, data, selected = 0, scale = 42, scroll = 0, history = [], future = [];
const label = n => (n/25).toFixed(2).replace(".",",") + " s";
const cameras = {still:"Fixe",in:"Zoom avant",out:"Zoom arrière",left:"Panoramique gauche",right:"Panoramique droite",up:"Vers le haut",down:"Vers le bas"};
const trans = {cut:"Coupe",fade:"Fondu enchaîné",black:"Fondu au noir",wipe:"Balayage",slide:"Glissement",circle:"Ouverture circulaire"};
const source = s => data.media.find(m=>m.id===s.id);
function timing(){
    let t=0;
    const times=data.shots.map((s,i)=>{
        const start=t, next=data.shots[i+1];
        const overlap=next && s.effect!=="cut" ? Math.min(s.fade,Math.floor(s.length/2),Math.floor(next.length/2)):0;
        t+=s.length-overlap;
        return {start,overlap};
    });
    return {times,t};
}
function node(tag, parent, text, cls){
    const e=document.createElement(tag);
    if(text!==null) e.textContent=text;
    if(cls) e.className=cls;
    parent.appendChild(e);
    return e;
}
function button(parent,title,fn,disabled=false,cls=""){
    const b=node("button",parent,title,cls);
    b.type="button"; b.disabled=disabled;b.onclick=fn;return b;
}
function modify(fn,record=true){
    if(record){
        history.push(JSON.stringify(data.shots)); if(history.length>30)history.shift();
        future=[];
    }
    fn();
    saved=JSON.stringify(data);props.value=saved;
    draw();
}
function transfer(from,to){
    modify(()=>{data.shots.splice(to,0,data.shots.splice(from,1)[0]);selected=to;});
}
function draw(){
    const box=root();if(!box || !data)return;
    const prev=box.querySelector(".rail"); if(prev)scroll=prev.scrollLeft;
    box.replaceChildren();
    const shots=data.shots;
    selected=Math.max(0,Math.min(selected,shots.length-1));
    const {times,t}=timing();
    const head=node("div",box,null,"tools");
    node("strong",head,"Timeline  ·  "+shots.length+" plan"+(shots.length>1?"s":"")+"  /  "+label(t));
    function undo(a,b){
        b.push(JSON.stringify(shots));
        modify(()=>data.shots=JSON.parse(a.pop()),false);
    }
    button(head,"Annuler",()=>undo(history,future),!history.length);
    button(head,"Rétablir",()=>undo(future,history),!future.length);
    button(head,"−",()=>{scale/=1.5;draw()},scale<12).title="Réduire la frise";
    button(head,"+",()=>{scale*=1.5;draw()},scale>145).title="Agrandir la frise";
    if(!data.media.length){
        node("p",box,"Choisissez des images ou des clips ci-dessus pour commencer.","hint");return;
    }
    const bin=node("div",box,null,"tools");
    const pick=node("select",bin,null);
    pick.setAttribute("aria-label","Média à ajouter");
    data.media.forEach((m,i)=>node("option",pick,(i+1)+" · "+m.name).value=i);
    button(bin,"+ Ajouter un plan",()=>modify(()=>{
        const m=data.media[+pick.value];selected=shots.length;
        shots.push({id:m.id,start:0,length:m.length,move:"still",effect:"cut",fade:12});
    }),shots.length>=150);
    if(!shots.length)return;
    const rail=node("div",box,null,"rail");
    let dragged=-1;
    shots.forEach((s,i)=>{
        const m=source(s), slot=node("div",rail,null,"slot");
        slot.style.width=Math.max(116,s.length*scale/25)+"px";
        node("span",slot,label(times[i].start),"stamp");
        const b=button(slot,"",()=>{selected=i;draw()},false,"shot"+(i===selected?" chosen":""));
        b.setAttribute("aria-label","Plan "+(i+1)+" · "+m.name);
        b.setAttribute("aria-pressed",String(i===selected));
        b.draggable=true;
        b.ondragstart=e=>{dragged=i;e.dataTransfer.setData("text/plain",String(i));};
        b.ondragend=()=>{dragged=-1};
        b.ondragover=e=>{if(dragged>=0){e.preventDefault();b.classList.add("over")}};
        b.ondragleave=()=>b.classList.remove("over");
        b.ondrop=e=>{e.preventDefault();if(dragged>=0)transfer(dragged,i)};
        const img=node("img",b,null);img.src="data:image/jpeg;base64,"+m.thumb;img.alt="";img.draggable=false;
        node("span",b,(i+1)+" · "+(m.frames?"Clip":"Image")+" · "+label(s.length),"caption");
        node("span",b,cameras[s.move],"motion");
        const handle=node("span",slot,"Ⅱ","trim");
        handle.title="Glissez pour ajuster la durée";
        handle.onpointerdown=e=>{
            e.preventDefault();
            const x=e.clientX, initial=s.length, max=m.frames?m.frames-s.start:90000;
            handle.setPointerCapture(e.pointerId);
            const length=ev=>Math.max(1,Math.min(max,initial+Math.round((ev.clientX-x)*25/scale)));
            handle.onpointermove=ev=>{
                slot.style.width=Math.max(116,length(ev)*scale/25)+"px";
                b.querySelector(".caption").textContent="Durée · "+label(length(ev));
            };
            handle.onpointercancel=()=>draw();
            handle.onpointerup=ev=>{
                handle.releasePointerCapture(ev.pointerId);
                modify(()=>{s.length=length(ev);selected=i});
            };
        };
        if(i<shots.length-1)node("span",slot,trans[s.effect]+(times[i].overlap?" · "+label(times[i].overlap):""),"join");
    });
    rail.scrollLeft=scroll;
    const active=rail.querySelector(".chosen");
    if(active){
        const a=active.getBoundingClientRect(),r=rail.getBoundingClientRect();
        if(a.left<r.left||a.left>r.right-55)rail.scrollLeft+=a.left-r.left-10;
    }
    const s=shots[selected],m=source(s), controls=node("div",box,null,"tools");
    node("strong",controls,"Plan "+(selected+1)+" · "+m.name);
    button(controls,"← Avant",()=>transfer(selected,selected-1),selected===0);
    button(controls,"Après →",()=>transfer(selected,selected+1),selected===shots.length-1);
    button(controls,"Dupliquer",()=>modify(()=>shots.splice(++selected,0,{...s})),shots.length>=150);
    button(controls,"Retirer",()=>modify(()=>shots.splice(selected,1)));
    const edit=node("div",box,null,"editors");
    function number(title,key,lo,hi,off=false){
        const n=node("input",node("label",edit,title),null);
        n.type="number";n.min=lo/25;n.max=hi/25;n.step="0.04";n.value=s[key]/25;n.disabled=off;
        n.onchange=()=>modify(()=>{
            s[key]=Math.max(lo,Math.min(hi,Math.round(+n.value*25)));
            if(m.frames)s.length=Math.min(s.length,m.frames-s.start);
        });
    }
    function select(title,key,values,off=false){
        const e=node("select",node("label",edit,title),null);
        Object.entries(values).forEach(([v,l])=>node("option",e,l).value=v);
        e.value=s[key];e.disabled=off;e.onchange=()=>modify(()=>s[key]=e.value);
    }
    if(m.frames)number("Début du clip (s)","start",0,m.frames-1);
    number("Durée (s)","length",1,m.frames?m.frames-s.start:90000);
    select("Caméra","move",cameras);
    const last=selected===shots.length-1;
    select("Transition vers le suivant","effect",trans,last);
    number("Fondu ou effet (s)","fade",1,75,last||s.effect==="cut");
    node("p",box,(m.frames?"Clip de "+label(m.frames)+(m.sound?" avec son. ":" sans son. "):"")+
        "Déplacez les vignettes ou tirez la poignée orange pour régler la durée. Le chevauchement est limité à la moitié de chaque plan.","hint");
}
function refresh(){
    if(!root())return;
    if(props.value!==saved){
        saved=props.value;data=JSON.parse(saved||'{"media":[],"shots":[]}');
        selected=0;history=[];future=[];draw();
    } else if(!root().childElementCount)draw();
}
refresh();
const timer=setInterval(()=>{if(!element.isConnected)clearInterval(timer);else refresh()},180);
