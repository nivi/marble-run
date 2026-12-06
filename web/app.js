import {loadMicroPython} from "./runtime/micropython.mjs";

const byId = id => document.getElementById(id);
const board = byId("board"), action = byId("start"), help = byId("guide");
const ctx = byId("actors").getContext("2d");
const held = new Set(), icons = {};
const pad = document.createElement("div");
pad.className = "stick";
let course = 0, pointer = null, dx = 0, dy = 0, last = 0;
let meta, choose, step, command, frame, audio;
const stateNames = {ready:"Ready to roll", racing:"Run in progress", paused:"Paused", won:"Finish reached", timeout:"Time expired"};
const read = key => {try { return localStorage.getItem("mc."+key); } catch { return null; }};
const save = (key,value) => {try { localStorage.setItem("mc."+key,value); } catch {}};
let sound = read("sound") !== "off";
function soundLabel(){
    byId("slabel").textContent = sound ? "Sound on" : "Sound off";
    byId("sound").setAttribute("aria-pressed",sound);
    byId("sound").setAttribute("aria-label",sound ? "Mute sound" : "Enable sound");
    document.querySelector(".sound-icon").textContent = sound ? "◖))" : "◖×";
}
function beep(frequency){
    if (!sound) return;
    try {
        audio ||= new AudioContext();
        audio.resume();
        const osc = audio.createOscillator(), vol = audio.createGain();
        osc.type="triangle"; osc.frequency.value=frequency;
        osc.connect(vol); vol.connect(audio.destination);
        vol.gain.setValueAtTime(.08,audio.currentTime);
        vol.gain.exponentialRampToValueAtTime(.001,audio.currentTime+.12);
        osc.start(); osc.stop(audio.currentTime+.13);
    } catch {}
}
function resetInput(){
    held.clear(); dx=dy=0; pointer=null; pad.remove();
}
function draw(newFrame){
    const previous = frame;
    frame = JSON.parse(newFrame);
    const [state, elapsed, gems, falls, total, sprites] = frame;
    const info = meta[course];
    const left = Math.max(0,Math.ceil(info.limit-elapsed));
    byId("time").textContent = "00:"+String(left).padStart(2,"0");
    byId("gems").textContent = gems+"/"+total;
    ctx.clearRect(0,0,720,488);
    for(const [kind,x,y] of sprites) ctx.drawImage(icons[kind],x-26,y-43,52,52);
    if (!previous || state!==previous[0]) {
        const labels = {ready:"Start run",racing:"Pause",paused:"Resume",won:course===5?"Race again":"Next race",timeout:"Try again"};
        action.innerHTML = "<span>"+(state==="racing"?"Ⅱ":"▸")+"</span>"+labels[state];
        byId("status").textContent = "● "+stateNames[state].toUpperCase();
        const overlay = byId("result");
        overlay.hidden = !["won","timeout","paused"].includes(state);
        overlay.textContent = state==="won" ? "Finish!  "+elapsed.toFixed(2)+" s" : stateNames[state];
        if(state==="won"){
            const key="best."+course;
            save(key,Math.min(Number(read(key))||Infinity,elapsed).toFixed(2));
            updateRecord();beep(1120);
        }
    }
    if(previous && previous[0]==="racing"){
        if(falls>previous[3])beep(156);
        else if(gems>previous[2])beep(880);
    }
}
function updateRecord(){
    const record=read("best."+course);
    byId("record").textContent=record ? record+" s" : "No run yet";
}
function select(index){
    resetInput();
    course=index;frame=null;
    document.querySelectorAll(".course").forEach((button,k)=>{
        button.classList.toggle("selected",k===index);
        button.setAttribute("aria-pressed",k===index);
    });
    byId("raceid").textContent="RACE "+String(index+1).padStart(2,"0")+" / 06";
    byId("name").textContent=meta[index].title;
    byId("art").src="art/course-"+(index+1)+".png";
    byId("art").alt=meta[index].description;
    updateRecord();draw(choose(index));
}
function pause(){
    if(frame?.[0]==="racing"){resetInput();draw(command("paused"));}
}
function start(){
    if(!frame)return;
    if(frame[0]==="racing"){pause();return;}
    if(frame[0]==="won")select((course+1)%6);
    if(frame[0]==="timeout")select(course);
    resetInput();draw(command("racing"));beep(560);
    last=performance.now();board.focus({preventScroll:true});
}
function loop(now){
    if(frame?.[0]==="racing"){
        const axis=(a,b)=>Number(held.has(a)||held.has(b));
        draw(step((now-last)/1000,dx+axis("ArrowRight","d")-axis("ArrowLeft","a"),dy+axis("ArrowDown","s")-axis("ArrowUp","w")));
    }
    last=now;requestAnimationFrame(loop);
}
action.addEventListener("click",start);
board.addEventListener("pointerdown",e=>{
    if(frame?.[0]!=="racing"||pointer)return;
    e.preventDefault();board.focus({preventScroll:true});
    board.setPointerCapture(e.pointerId);
    pointer={id:e.pointerId,x:e.clientX,y:e.clientY};
    const box=board.getBoundingClientRect();
    pad.style.left=(e.clientX-box.left)+"px";pad.style.top=(e.clientY-box.top)+"px";
    pad.style.setProperty("--x","0px");pad.style.setProperty("--y","0px");board.append(pad);
});
board.addEventListener("pointermove",e=>{
    if(pointer?.id!==e.pointerId)return;
    dx=(e.clientX-pointer.x)/42;dy=(e.clientY-pointer.y)/42;
    const scale=Math.max(1,Math.hypot(dx,dy));
    pad.style.setProperty("--x",dx/scale*22+"px");pad.style.setProperty("--y",dy/scale*22+"px");
});
for(const event of ["pointerup","pointercancel","lostpointercapture"])board.addEventListener(event,e=>{
    if(pointer?.id===e.pointerId){pointer=null;dx=dy=0;pad.remove();}
});
const keys=["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","a","d","w","s"];
document.addEventListener("keydown",e=>{
    if(help.open)return;
    if(keys.includes(e.key)&&frame?.[0]==="racing"){e.preventDefault();held.add(e.key);}
    if(e.key==="Escape")pause();
    if(e.code==="Space" && document.activeElement===board && !e.repeat){e.preventDefault();start();}
});
document.addEventListener("keyup",e=>held.delete(e.key));
window.addEventListener("blur",pause);
document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
byId("help").onclick=()=>{pause();help.showModal();};
byId("playTab").onclick=()=>{board.focus();};
byId("sound").onclick=()=>{sound=!sound;save("sound",sound?"on":"off");soundLabel();beep(560);};
soundLabel();
try {
    const [mp,src,courseInfo] = await Promise.all([
        loadMicroPython({url:new URL("runtime/micropython.wasm",location.href).href,heapsize:2*1024*1024}),
        fetch("engine.py").then(r=>r.text()),
        fetch("art/courses.json").then(r=>r.json()),
        ...["ball","gem","guard"].map(async k=>{const im=new Image();im.src="art/"+k+".png";await im.decode();icons[k]=im;})
    ]);
    meta=courseInfo;
    mp.runPython(src+`
import json
def snapshot():
    return json.dumps([race.state,race.time,race.gems,race.falls,len(race.course.prizes),race.sprites()])
def choose(i):
    global race
    race=Race(i)
    return snapshot()
def tick(t,x,y):
    race.step(t,x,y)
    return snapshot()
def command(state):
    race.state=state
    return snapshot()
`);
    choose=mp.globals.get("choose");step=mp.globals.get("tick");command=mp.globals.get("command");
    meta.forEach((c,i)=>{
        const b=document.createElement("button");b.className="course";
        b.innerHTML='<img class="thumb" alt="" src="art/course-'+(i+1)+'.png"><span class="course-copy"><span class="course-meta">'+String(i+1).padStart(2,"0")+' / '+c.rank+'</span><span class="course-title">'+c.title+'</span></span><span class="chev">›</span>';
        b.onclick=()=>select(i);byId("list").append(b);
    });
    select(0);action.disabled=false;requestAnimationFrame(loop);
} catch(e){
    byId("status").textContent="Game failed to load · Reload to retry";console.error(e);
}
