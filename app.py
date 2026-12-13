import json, math, random, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import mesa

HOST, PORT = "127.0.0.1", 8765
BUDGET, COST, TICK, RANGE, MAX_BLOONS = 500, 200, .25, 2.0, 5
BLOONS = [("Red",1,"#f04444"),("Blue",2,"#42a5f5"),("Green",3,"#46c878"),("Yellow",4,"#ffd34d"),("Pink",5,"#ff82c8")]
SCENARIOS = {
"Single file":{"w":8,"h":6,"path":[(0,1),(1,1),(2,1),(3,1),(4,1),(5,1),(6,1),(7,1),(7,2),(7,3),(7,4),(7,5)],"schedule":{1:1,5:1,9:1,13:1,17:1}},
"Clustered":{"w":10,"h":7,"path":[(0,3),(1,3),(2,3),(3,3),(3,2),(3,1),(4,1),(5,1),(6,1),(6,2),(6,3),(7,3),(8,3),(8,4),(8,5),(9,5)],"schedule":{1:3,2:2}},
"Spaced":{"w":12,"h":8,"path":[(0,0),(1,0),(2,0),(3,0),(3,1),(3,2),(4,2),(5,2),(6,2),(6,3),(6,4),(5,4),(4,4),(4,5),(4,6),(5,6),(6,6),(7,6),(8,6),(9,6),(10,6),(11,6),(11,7)],"schedule":{1:1,7:1,13:1,19:1,25:1}}
}
def dist(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
def valid_cells(name):
    s=SCENARIOS[name]; path=set(s["path"])
    return [(x,y) for y in range(s["h"]) for x in range(s["w"]) if (x,y) not in path]

class TowerDefenseModel(mesa.Model):
    def __init__(self,name="Single file",placements=None,seed=42):
        super().__init__(rng=seed); self.name=name; s=SCENARIOS[name]
        self.width,self.height=s["w"],s["h"]; self.path=list(s["path"]); self.schedule=dict(s["schedule"])
        self.towers=[]; self.enemies=[]; self.projectiles=[]; self.budget=BUDGET; self.turn=0; self.elapsed=0
        self.spawned=self.defeated=self.escaped=self.hits=0; self.wave_started=self.wave_complete=False
        self.message="Deploy towers near the route, then press Play."
        for p in placements or []: self.place_tower(p)
    def place_tower(self,pos):
        if self.wave_started or pos not in valid_cells(self.name) or any(t["pos"]==pos for t in self.towers) or self.budget<COST: return False
        self.towers.append({"pos":pos,"cooldown":0.0,"shots":0}); self.budget-=COST; self.message=f"Dart Monkey placed at {pos}."; return True
    def step(self):
        if self.wave_complete:return
        self.wave_started=True; self.turn+=1; self.elapsed+=TICK; self.projectiles=[]
        for _ in range(self.schedule.get(self.turn,0)):
            if self.spawned<MAX_BLOONS:
                k,h,c=BLOONS[self.spawned]; self.enemies.append({"id":self.spawned+1,"kind":k,"hp":h,"max_hp":h,"color":c,"index":0,"progress":0.0,"alive":True,"escaped":False}); self.spawned+=1
        for e in self.enemies:
            if e["alive"] and not e["escaped"]:
                e["progress"]+=TICK
                while e["progress"]>=1 and e["index"]<len(self.path)-1:e["progress"]-=1;e["index"]+=1
        for t in self.towers:
            t["cooldown"]=max(0,t["cooldown"]-TICK)
            if t["cooldown"]>0:continue
            targets=[e for e in self.enemies if e["alive"] and not e["escaped"] and dist(t["pos"],self.path[e["index"]])<=RANGE]
            if not targets:continue
            targets.sort(key=lambda e:(e["index"],e["progress"]),reverse=True)
            for e in targets[:2]:
                self.projectiles.append({"from":[t["pos"][0]+.5,t["pos"][1]+.5],"to":[self.path[e["index"]][0]+.5,self.path[e["index"]][1]+.5],"color":"#fff2a6"})
                e["hp"]-=1;self.hits+=1;t["shots"]+=1
                if e["hp"]<=0:e["alive"]=False;self.defeated+=1
            t["cooldown"]=.95
        for e in self.enemies:
            if e["alive"] and not e["escaped"] and e["index"]==len(self.path)-1:e["escaped"]=True;self.escaped+=1
        if self.spawned==MAX_BLOONS and all(not e["alive"] or e["escaped"] for e in self.enemies):
            self.wave_complete=True;self.message="Round complete. Reset to play again."
        else:self.message=f"Simulation running · turn {self.turn}"
    def data(self):
        enemies=[]
        for e in self.enemies:
            if e["alive"] and not e["escaped"]:
                i=e["index"];j=min(i+1,len(self.path)-1);a,b=self.path[i],self.path[j];p=e["progress"]
                enemies.append({"id":e["id"],"kind":e["kind"],"hp":e["hp"],"maxHp":e["max_hp"],"color":e["color"],"x":a[0]+(b[0]-a[0])*p,"y":a[1]+(b[1]-a[1])*p})
        return {"width":self.width,"height":self.height,"path":[{"x":x,"y":y} for x,y in self.path],"towers":[{"x":t["pos"][0],"y":t["pos"][1],"shots":t["shots"]} for t in self.towers],"enemies":enemies,"projectiles":self.projectiles,"turn":self.turn,"budget":self.budget,"spawned":self.spawned,"defeated":self.defeated,"escaped":self.escaped,"hits":self.hits,"waveComplete":self.wave_complete,"waveStarted":self.wave_started,"scenario":self.name,"maxEnemies":MAX_BLOONS,"message":self.message}

def ai_placements(name):
    path=SCENARIOS[name]["path"]; candidates=valid_cells(name);chosen=[]; uncovered=set(range(len(path)))
    while len(chosen)<BUDGET//COST and candidates:
        best=max(candidates,key=lambda p:(100*sum(1 for i,q in enumerate(path) if dist(p,q)<=RANGE and i in uncovered)+sum(1 for q in path if dist(p,q)<=RANGE)))
        chosen.append(best);candidates.remove(best)
        for i,q in enumerate(path):
            if dist(best,q)<=RANGE:uncovered.discard(i)
        if not uncovered:break
    return chosen
def random_placements(name,seed):
    c=valid_cells(name);return random.Random(seed).sample(c,min(BUDGET//COST,len(c)))
def experiment(name,placements):
    m=TowerDefenseModel(name,placements)
    while not m.wave_complete and m.turn<1000:m.step()
    return {"defeated":m.defeated,"escaped":m.escaped,"hits":m.hits,"turns":m.turn}
def comparison():
    out=[]
    for n in SCENARIOS:
        ai=experiment(n,ai_placements(n)); trials=[experiment(n,random_placements(n,100+i)) for i in range(10)]
        avg={k:sum(t[k] for t in trials)/len(trials) for k in ("defeated","escaped","hits","turns")}
        out.append({"scenario":n,"ai":ai,"random":avg})
    return out

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bloon Defense / TD</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:22px;background:radial-gradient(ellipse at 10% 0%,#172b49,transparent 45%),#080d18;color:#e8f0ff;font-family:Inter,system-ui,Segoe UI,sans-serif}.app{max-width:1600px;margin:auto}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}.brand{display:flex;align-items:center;gap:12px}.mark{width:44px;height:44px;border-radius:14px;background:linear-gradient(135deg,#5eead4,#60a5fa);display:grid;place-items:center;color:#08111f;font-size:23px;font-weight:1000}.eyebrow{font-size:10px;letter-spacing:2px;color:#7f91b4;font-weight:900}.heading{font-size:22px;font-weight:950;letter-spacing:-.7px}.chip{border:1px solid #33415f;background:#151d32;padding:9px 12px;border-radius:11px;color:#a8bad9;font-size:11px;font-weight:800}.hud{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin-bottom:12px}.stat{padding:13px 15px;border:1px solid #283552;background:linear-gradient(145deg,#151d32,#101728);border-radius:14px}.stat span{display:block;color:#8092b4;font-size:10px;text-transform:uppercase;letter-spacing:1.2px;font-weight:850}.stat strong{display:block;font-size:25px;line-height:1.5}.stat small{color:#687b9d;font-size:10px}.layout{display:grid;grid-template-columns:minmax(0,1fr) 245px;gap:12px}.arena,.side,.results{border:1px solid #283552;background:#10192a;border-radius:16px;overflow:hidden}.arena-head{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:12px 15px;border-bottom:1px solid #24314a;background:#111b2e;flex-wrap:wrap}.arena-title{font-size:12px;font-weight:900;letter-spacing:.6px}.legend{font-size:10px;color:#8496b8;display:flex;gap:12px}.dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:4px}.canvas-wrap{padding:10px;background:#0e1728}.game{display:block;width:100%;height:auto;aspect-ratio:1.65;border-radius:11px;cursor:crosshair}.foot{font-size:11px;color:#8294b5;padding:10px 14px;border-top:1px solid #24314a;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.side{padding:14px;display:flex;flex-direction:column;gap:15px}.sect{font-size:10px;text-transform:uppercase;letter-spacing:1.6px;color:#8396ba;font-weight:950;margin-bottom:9px}.select{width:100%;padding:10px;background:#0d1525;color:#dce7fb;border:1px solid #33415e;border-radius:10px;margin-bottom:9px}.tower{padding:11px;border:1px solid #30405f;border-radius:12px;background:#18243a;display:flex;align-items:center;gap:9px}.icon{width:40px;height:40px;border-radius:12px;background:#173d66;display:grid;place-items:center;font-size:22px}.tower strong{font-size:12px;display:block}.tower small{color:#90a2c3;font-size:10px}.price{margin-left:auto;color:#6ee7b7;font-size:11px;font-weight:950}.controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.btn{border:1px solid #354563;background:#1a2740;color:#e4edff;border-radius:10px;padding:11px 8px;font-size:11px;font-weight:850;cursor:pointer}.btn:hover{border-color:#69d9d0;background:#233752}.btn.primary{background:linear-gradient(135deg,#0f9e91,#147dc0);border:0}.btn:disabled{opacity:.4}.full{grid-column:span 2}.check{font-size:11px;color:#a1b2d0;display:flex;gap:8px;margin:9px 0}.status{border:1px solid #2c3b59;background:#0e1728;border-radius:11px;padding:11px;font-size:11px;color:#9eb1d2;line-height:1.5}.status b{color:#70e6c4}.progress{height:5px;background:#25324c;border-radius:9px;overflow:hidden;margin-top:8px}.progress div{height:100%;background:linear-gradient(90deg,#4adeb8,#60a5fa);width:0%}.muted{color:#7185a8;font-size:10px;line-height:1.5}.results{margin-top:12px;padding:14px;overflow:auto}.results h3{font-size:13px}.results table{width:100%;border-collapse:collapse;font-size:11px;min-width:600px}.results th,.results td{text-align:left;padding:9px;border-bottom:1px solid #26324a}.results th{color:#8195b8;font-size:9px;text-transform:uppercase}.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);padding:10px 15px;border:1px solid #35506d;background:#111e33;border-radius:11px;color:#dceaff;opacity:0;pointer-events:none}.toast.show{opacity:1}@media(max-width:900px){body{padding:12px}.layout{grid-template-columns:1fr}.side{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.hud{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:560px){.side{display:flex}.hud{grid-template-columns:repeat(2,minmax(0,1fr))}.heading{font-size:17px}.game{aspect-ratio:1.05}}
</style></head><body><main class="app">
<header class="top"><div class="brand"><div class="mark">✦</div><div><div class="eyebrow">MESA SIMULATION LAB</div><div class="heading">BLOON DEFENSE <span style="color:#5eead4">/ TD</span></div></div></div><div class="chip" id="round">ROUND 01 · READY</div></header>
<section class="hud"><div class="stat"><span>Cash remaining</span><strong id="cash">$500</strong><small>Starting budget $500</small></div><div class="stat"><span>Dart Monkeys</span><strong id="nt">0</strong><small>$200 each</small></div><div class="stat"><span>Bloons popped</span><strong id="pop">0</strong><small>Out of 5 bloons</small></div><div class="stat"><span>Leaks</span><strong id="leak">0</strong><small>Bloons reaching exit</small></div><div class="stat"><span>Dart hits</span><strong id="hits">0</strong><small id="turn">Turn 0</small></div></section>
<div class="layout"><section class="arena"><div class="arena-head"><div class="arena-title">TACTICAL ARENA <span id="map" style="color:#6ee7d1"></span></div><div class="legend"><span><i class="dot" style="background:#c4a77b"></i>Track</span><span><i class="dot" style="background:#60a5fa"></i>Range</span><span><i class="dot" style="background:#f04444"></i>Bloons</span></div></div><div class="canvas-wrap"><canvas id="game" class="game" width="1200" height="720"></canvas></div><div class="foot"><span>Click an empty tile to deploy a tower before the round starts.</span><span id="phase">● SYSTEM READY</span></div></section>
<aside class="side"><div><div class="sect">Deployment</div><select id="scenario" class="select"><option>Single file</option><option>Clustered</option><option>Spaced</option></select><div class="tower"><div class="icon">🏹</div><div><strong>Dart Monkey</strong><small>Damage 1 · Pierce 2</small></div><div class="price">$200</div></div></div>
<div><div class="sect">Round controls</div><div class="controls"><button class="btn primary" id="play">▶ Play</button><button class="btn" id="pause">Ⅱ Pause</button><button class="btn" id="step">↦ Step</button><button class="btn" id="reset">↻ Reset</button><button class="btn full" id="ai">✦ Greedy AI placement</button><button class="btn full" id="compare">⇄ AI vs Random tests</button></div></div>
<div><div class="sect">Visual settings</div><label class="check"><input id="ranges" type="checkbox" checked> Show tower ranges</label><label class="check"><input id="fx" type="checkbox" checked> Projectile & impact effects</label></div>
<div class="status"><b id="stitle">Ready to defend</b><div id="msg">Deploy towers near the route, then start the round.</div><div class="progress"><div id="bar"></div></div></div><div class="muted">Mesa model · Greedy route-coverage strategy · Random-placement baseline<br>BTD6-inspired educational simulation, not a full game recreation.</div></aside></div>
<section class="results" id="results" hidden><h3>AI placement vs random placement · 10 trials per map</h3><div id="resulttable"></div></section></main><div class="toast" id="toast"></div>
<script>
const $=id=>document.getElementById(id),c=$('game'),x=c.getContext('2d');let S=null,run=false,last=0,anim=0,ranges=true,fx=true,hover=null,shots=[],bursts=[],busy=false;
async function act(action,extra={}){try{const r=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...extra})});const d=await r.json();if(d.state)update(d.state);if(d.results)results(d.results);if(d.message)toast(d.message);return d}catch(e){toast('Server connection lost');return{}}}
function toast(t){let z=$('toast');z.textContent=t;z.classList.add('show');setTimeout(()=>z.classList.remove('show'),1800)}
function dim(){let w=c.clientWidth||900,h=c.clientHeight||550,r=devicePixelRatio||1;if(c.width!==Math.round(w*r)||c.height!==Math.round(h*r)){c.width=w*r;c.height=h*r}x.setTransform(r,0,0,r,0,0);let u=Math.min((w-40)/S.width,(h-40)/S.height);return{w,h,u,ox:(w-S.width*u)/2,oy:(h-S.height*u)/2}}
function pxy(p,d){return{x:d.ox+(p.x+.5)*d.u,y:d.oy+(p.y+.5)*d.u}}
function update(n){if(S&&n.turn!==S.turn){let d=dim();(n.projectiles||[]).forEach(b=>{let a=pxy({x:b.from[0]-.5,y:b.from[1]-.5},d),z=pxy({x:b.to[0]-.5,y:b.to[1]-.5},d);shots.push({a,z,t:anim,dur:.19});bursts.push({p:z,t:anim+.14})})}S=n;hud();draw()}
function hud(){$('cash').textContent='$'+S.budget;$('nt').textContent=S.towers.length;$('pop').textContent=S.defeated;$('leak').textContent=S.escaped;$('hits').textContent=S.hits;$('turn').textContent='Turn '+S.turn;$('round').textContent='ROUND 01 · '+(S.waveComplete?'COMPLETE':run?'IN PROGRESS':S.waveStarted?'PAUSED':'READY');$('map').textContent='· '+S.scenario.toUpperCase();$('phase').textContent=S.waveComplete?'● ROUND COMPLETE':run?'● LIVE SIMULATION':S.waveStarted?'● PAUSED':'● SYSTEM READY';$('stitle').textContent=S.waveComplete?'Round complete':run?'Defence in progress':S.waveStarted?'Simulation paused':'Ready to defend';$('msg').textContent=S.message;$('bar').style.width=100*(S.defeated+S.escaped)/S.maxEnemies+'%';$('play').disabled=run||S.waveComplete;$('pause').disabled=!run;$('step').disabled=S.waveComplete;$('ai').disabled=S.waveStarted}
function draw(){if(!S)return;let d=dim(),{w,h,u}=d;x.clearRect(0,0,w,h);let g=x.createLinearGradient(0,0,w,h);g.addColorStop(0,'#14263a');g.addColorStop(1,'#0b1726');x.fillStyle=g;x.fillRect(0,0,w,h);
for(let y=0;y<S.height;y++)for(let xx=0;xx<S.width;xx++){let a=d.ox+xx*u,b=d.oy+y*u;x.fillStyle=(xx+y)%2?'#183247':'#1a3647';x.fillRect(a+1,b+1,u-2,u-2);x.strokeStyle='#ffffff08';x.strokeRect(a+1,b+1,u-2,u-2)}
x.lineCap='round';x.lineJoin='round';x.beginPath();S.path.forEach((p,i)=>{let q=pxy(p,d);i?x.lineTo(q.x,q.y):x.moveTo(q.x,q.y)});x.strokeStyle='#0a1522';x.lineWidth=u*.73;x.stroke();x.strokeStyle='#a88d68';x.lineWidth=u*.57;x.stroke();x.strokeStyle='#d3bb91';x.lineWidth=1.4;x.setLineDash([5,7]);x.stroke();x.setLineDash([]);
[[S.path[0],'IN','#42df9a'],[S.path.at(-1),'OUT','#ff6679']].forEach(([p,t,col])=>{let q=pxy(p,d);x.beginPath();x.arc(q.x,q.y,u*.22,0,7);x.fillStyle=col;x.fill();x.fillStyle='#081421';x.font=`900 ${Math.max(8,u*.15)}px system-ui`;x.textAlign='center';x.textBaseline='middle';x.fillText(t,q.x,q.y)});
if(ranges)S.towers.forEach(t=>{let q=pxy({x:t.x,y:t.y},d);x.beginPath();x.arc(q.x,q.y,u*2,0,7);x.fillStyle='#60a5fa0c';x.fill();x.strokeStyle='#60a5fa24';x.stroke()});
if(hover){let q=pxy(hover,d);x.strokeStyle='#5eead4';x.lineWidth=2;x.strokeRect(q.x-u/2+2,q.y-u/2+2,u-4,u-4)}
S.towers.forEach(t=>{let q=pxy({x:t.x,y:t.y},d);x.save();x.shadowColor='#4f9cff66';x.shadowBlur=14;x.beginPath();x.arc(q.x,q.y,u*.28,0,7);x.fillStyle='#2468a3';x.fill();x.restore();x.strokeStyle='#8bdcff';x.lineWidth=2;x.stroke();x.beginPath();x.moveTo(q.x,q.y);x.lineTo(q.x+u*.18,q.y-u*.18);x.strokeStyle='#d8f2ff';x.lineWidth=Math.max(3,u*.08);x.stroke();x.fillStyle='#e9f8ff';x.font=`900 ${Math.max(8,u*.16)}px system-ui`;x.textAlign='center';x.fillText('D',q.x,q.y+u*.06)});
S.enemies.forEach(e=>{let q=pxy(e,d),r=u*.18;x.save();x.shadowColor=e.color;x.shadowBlur=14;x.beginPath();x.arc(q.x,q.y,r,0,7);x.fillStyle=e.color;x.fill();x.restore();x.beginPath();x.arc(q.x-r*.25,q.y-r*.28,r*.27,0,7);x.fillStyle='#ffffffc7';x.fill();if(e.maxHp>1){x.fillStyle='#29354b';x.fillRect(q.x-r,q.y-r-8,r*2,4);x.fillStyle='#78f0c1';x.fillRect(q.x-r,q.y-r-8,r*2*Math.max(0,e.hp/e.maxHp),4)}});
if(fx){shots.forEach(b=>{let t=(anim-b.t)/b.dur;if(t<0||t>=1)return;let a={x:b.a.x+(b.z.x-b.a.x)*t,y:b.a.y+(b.z.y-b.a.y)*t};x.save();x.shadowColor='#fff2a6';x.shadowBlur=12;x.beginPath();x.moveTo(a.x,a.y);x.lineTo(a.x-9,a.y+4);x.strokeStyle='#fff2a6';x.lineWidth=3;x.stroke();x.restore()});bursts.forEach(b=>{let t=(anim-b.t)/.3;if(t<0||t>1)return;x.beginPath();x.arc(b.p.x,b.p.y,4+t*15,0,7);x.strokeStyle=`rgba(255,231,153,${1-t})`;x.stroke()})}shots=shots.filter(b=>anim-b.t<b.dur);bursts=bursts.filter(b=>anim-b.t<.3)}
function results(rows){$('results').hidden=false;$('resulttable').innerHTML='<table><tr><th>Scenario</th><th>AI pops</th><th>Random avg</th><th>AI leaks</th><th>Random avg</th><th>AI hits</th><th>Random avg</th><th>AI turns</th><th>Random avg</th></tr>'+rows.map(r=>`<tr><td>${r.scenario}</td><td>${r.ai.defeated}</td><td>${r.random.defeated.toFixed(2)}</td><td>${r.ai.escaped}</td><td>${r.random.escaped.toFixed(2)}</td><td>${r.ai.hits}</td><td>${r.random.hits.toFixed(2)}</td><td>${r.ai.turns}</td><td>${r.random.turns.toFixed(2)}</td></tr>`).join('')+'</table>'}
$('play').onclick=()=>{run=true;act('play');hud()};$('pause').onclick=()=>{run=false;act('pause');hud()};$('step').onclick=()=>{run=false;act('step')};$('reset').onclick=()=>{run=false;act('reset')};$('ai').onclick=()=>{run=false;act('ai')};$('scenario').onchange=e=>{run=false;act('scenario',{name:e.target.value})};$('ranges').onchange=e=>{ranges=e.target.checked;draw()};$('fx').onchange=e=>{fx=e.target.checked;draw()};$('compare').onclick=async()=>{
    let b=$('compare');
    if(b.disabled)return;

    b.disabled=true;
    b.textContent='Running 30 tests…';

    $('stitle').textContent='Comparison running';
    $('msg').textContent='Testing AI placement against random placements across all 3 maps. Please wait…';
    toast('Running 30 simulations…');

    $('results').hidden=false;
    $('resulttable').innerHTML='<p style="color:#9eb1d2">Running simulations… Results will appear here shortly.</p>';
    $('results').scrollIntoView({behavior:'smooth',block:'start'});

    try {
        let d=await act('compare');

        if(d.results){
            results(d.results);
            $('stitle').textContent='Comparison complete';
            $('msg').textContent='The results compare greedy AI placement with the average of 10 random-placement trials per map.';
            $('results').scrollIntoView({behavior:'smooth',block:'start'});
        } else {
            $('msg').textContent='No results returned. Check the terminal for errors.';
        }
    } catch(e) {
        $('msg').textContent='Comparison failed. Check the terminal for an error.';
    } finally {
        b.disabled=false;
        b.textContent='⇄ AI vs Random tests';
    }
};
c.onmousemove=e=>{let r=c.getBoundingClientRect(),d=dim(),gx=Math.floor((e.clientX-r.left-d.ox)/d.u),gy=Math.floor((e.clientY-r.top-d.oy)/d.u);hover=gx>=0&&gy>=0&&gx<S.width&&gy<S.height?{x:gx,y:gy}:null};c.onmouseleave=()=>hover=null;c.onclick=e=>{if(S.waveStarted)return;let r=c.getBoundingClientRect(),d=dim(),gx=Math.floor((e.clientX-r.left-d.ox)/d.u),gy=Math.floor((e.clientY-r.top-d.oy)/d.u);if(gx>=0&&gy>=0&&gx<S.width&&gy<S.height)act('place',{x:gx,y:gy})};
function frame(t){if(!last)last=t;let dt=Math.min(.05,(t-last)/1000);last=t;anim+=dt;if(run&&t-(frame.tick||0)>=250){frame.tick=t;act('tick').then(()=>{if(S.waveComplete){run=false;hud()}})}draw();requestAnimationFrame(frame)}
(async()=>{let r=await fetch('/api/state'),d=await r.json();update(d.state);$('scenario').value=S.scenario;requestAnimationFrame(frame);window.addEventListener('resize',draw)})();
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    # Shared class-level game state. Never assign model/paused on self:
    # each HTTP request gets a new Handler instance.
    model = TowerDefenseModel()
    paused = True
    lock = threading.RLock()

    def log_message(self, fmt, *args):
        pass

    def respond(self, obj, status=200, ctype="application/json; charset=utf-8"):
        body = (
            json.dumps(obj).encode()
            if ctype.startswith("application/json")
            else obj.encode()
        )
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        cls = type(self)
        path = urlparse(self.path).path

        if path == "/":
            self.respond(PAGE, ctype="text/html; charset=utf-8")
        elif path == "/api/state":
            with cls.lock:
                self.respond({"state": cls.model.data(), "paused": cls.paused})
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self):
        cls = type(self)
        if urlparse(self.path).path != "/api/action":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self.respond({"ok": False, "message": "Invalid request"}, 400)
            return

        action = data.get("action", "")

        with cls.lock:
            model = cls.model

            if action == "play":
                if not model.wave_complete:
                    cls.paused = False
                    model.message = "Round running."

            elif action == "pause":
                cls.paused = True
                model.message = "Simulation paused."

            elif action == "tick":
                if not cls.paused and not model.wave_complete:
                    model.step()
                if model.wave_complete:
                    cls.paused = True

            elif action == "step":
                cls.paused = True
                model.step()

            elif action == "reset":
                cls.paused = True
                cls.model = TowerDefenseModel(model.name)
                model = cls.model

            elif action == "scenario":
                name = data.get("name", "Single file")
                if name not in SCENARIOS:
                    name = "Single file"
                cls.paused = True
                cls.model = TowerDefenseModel(name)
                model = cls.model

            elif action == "place":
                position = (int(data.get("x", -1)), int(data.get("y", -1)))
                if not model.place_tower(position):
                    model.message = (
                        "Can't place there: track, occupied tile, "
                        "insufficient cash, or round already started."
                    )

            elif action == "ai":
                if not model.wave_started:
                    cls.model = TowerDefenseModel(
                        model.name, ai_placements(model.name)
                    )
                    model = cls.model
                    model.message = (
                        f"Greedy AI deployed {len(model.towers)} towers."
                    )
                else:
                    model.message = "Reset before changing tower placement."

            elif action == "compare":
                results = comparison()
                self.respond({
                    "ok": True,
                    "state": model.data(),
                    "results": results
                })
                return

            else:
                self.respond(
                    {"ok": False, "message": "Unknown action"}, status=400
                )
                return

            self.respond({
                "ok": True,
                "state": model.data(),
                "message": model.message
            })

def main():
    server=ThreadingHTTPServer((HOST,PORT),Handler)
    print(f"\nBloon Defense running at http://{HOST}:{PORT}\nPress Ctrl+C to stop.\n")
    try:server.serve_forever()
    except KeyboardInterrupt:print("\nServer stopped.")
    finally:server.server_close()
if __name__=="__main__":main()
