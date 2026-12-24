export interface ArenaQuestion {
  id: string;
  q: string;
  o: string[];
  a: number;
  w: string;
  difficulty?: 'easy' | 'medium' | 'hard';
}

export interface ArenaLearnCard {
  c: string;
  q: string;
  a: string;
}

export interface ArenaCoreConfig {
  title: string;
  subject: string;
  grade: number;
  bossName: string;
  mode?: 'khan_kids' | 'dnd_prodigy' | 'street_fighter';
  questions: ArenaQuestion[];
  cards: ArenaLearnCard[];
  dictionary?: Record<string, [string, string]>;
}

/**
 * Generates a self-contained, zero-external-URL 100dvh HTML5 game engine
 * with articulated Canvas 2D fighters, .qpanel quiz loop, Learn Cards, and Bilingual LLE.
 */
export function buildArenaHtml(cfg: ArenaCoreConfig): string {
  const mode = cfg.mode || (cfg.grade <= 3 ? 'khan_kids' : cfg.grade <= 7 ? 'dnd_prodigy' : 'street_fighter');
  const qsJson = JSON.stringify(cfg.questions);
  const cardsJson = JSON.stringify(cfg.cards);
  const dictJson = JSON.stringify(cfg.dictionary || {});

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${cfg.title}</title>
<style>
:root{
  --bg:#0c0a18;--panel:#161226;--panel2:#1f1936;--line:#2d2450;--line2:#463a72;
  --ink:#f2eeff;--ink2:#b6aede;--dim:#7a6fa0;
  --cyan:#22d3ee;--gold:#fbbf24;--green:#22c55e;--rose:#f43f5e;--violet:#a78bfa;
  --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;overflow:hidden}
body{background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.game{height:100dvh;display:flex;flex-direction:column;overflow:hidden}
.hud{flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:8px 13px 6px;border-bottom:1px solid var(--line);background:rgba(22,18,38,.94)}
.hud .side{flex:1;display:flex;flex-direction:column;gap:3px}
.hud .nm{font-size:10.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
.hud .hpbar{height:9px;background:#241d3d;border-radius:5px;overflow:hidden;border:1px solid var(--line)}
.hud .hpbar i{display:block;height:100%;width:100%;transition:width .35s cubic-bezier(.4,0,.2,1)}
.hud .p .hpbar i{background:linear-gradient(90deg,#22c55e,#4ade80)}
.hud .e .hpbar i{background:linear-gradient(90deg,#f43f5e,#fb7185)}
.hud .e{text-align:right}
.hud .e .hpbar{transform:scaleX(-1)}
.hud .vs{font-family:var(--mono);font-size:11px;font-weight:800;color:var(--gold);padding:0 4px}
.field{flex:1 1 auto;min-height:0;position:relative;overflow:hidden}
canvas{display:block;width:100%;height:100%}
.qpanel{flex:0 0 auto;border-top:1px solid var(--line2);background:var(--panel);padding:9px 12px 11px;max-height:44vh;overflow-y:auto}
.qhead{display:flex;align-items:center;gap:7px;margin-bottom:6px}
.qnum{font-family:var(--mono);font-size:10px;font-weight:800;color:var(--cyan);background:rgba(34,211,238,.12);border:1px solid rgba(34,211,238,.32);padding:2px 8px;border-radius:999px}
.qt{font-size:13.5px;font-weight:650;line-height:1.42;flex:1}
.qo{display:grid;grid-template-columns:1fr 1fr;gap:6px}
@media(max-width:620px){.qo{grid-template-columns:1fr}}
.qop{min-height:44px;border:1px solid var(--line2);border-radius:8px;padding:8px 10px;cursor:pointer;font-size:12.5px;color:var(--ink2);background:rgba(255,255,255,.03);text-align:left}
.qop:hover:not(.dead){border-color:var(--cyan);background:rgba(34,211,238,.1);color:var(--ink)}
.qop.ok{border-color:var(--green);background:rgba(34,197,94,.24);color:#d7ffe6;font-weight:700}
.qop.no{border-color:var(--rose);background:rgba(244,63,94,.18);color:#ffd6dd}
.qop.dead{opacity:.45;cursor:default}
.qwhy{margin-top:6px;font-size:12px;line-height:1.45;padding:7px 10px;border-radius:7px;display:none}
.qwhy.show{display:block}
.qwhy.ok{background:rgba(34,197,94,.12);color:#a7f3c4}
.qwhy.no{background:rgba(244,63,94,.1);color:#ffbcc7}
.scr,.learn{position:absolute;inset:0;display:none;z-index:20;background:rgba(12,10,24,.985);padding:16px;overflow-y:auto}
.scr.on{display:grid;place-items:center}
.learn.on{display:flex;flex-direction:column;z-index:30}
.btn{min-height:44px;background:var(--gold);color:#1a1200;border:0;border-radius:10px;padding:10px 20px;font:inherit;font-weight:800;cursor:pointer}
.btn.ghost{background:transparent;color:var(--ink2);border:1px solid var(--line2)}
.lbody{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;margin-top:10px}
.card{background:var(--panel);border:1px solid var(--line2);border-radius:11px;padding:12px;cursor:pointer}
.card .ca{margin-top:8px;padding-top:8px;border-top:1px dashed var(--line2);color:#b6f5cd;display:none}
.card.open .ca{display:block}
#wp{position:fixed;left:50%;bottom:0;transform:translate(-50%,140%);transition:transform .28s;background:#241d3d;color:#fff;border-radius:14px 14px 0 0;padding:11px 17px;z-index:200;min-width:min(500px,92vw)}
#wp.up{transform:translate(-50%,0)}
.tapable{cursor:pointer;border-bottom:1px dotted rgba(251,191,36,.5)}
</style>
</head>
<body>
<div class="game">
  <div class="hud">
    <div class="side p"><div class="nm" id="pName">You · 100</div><div class="hpbar"><i id="pHp"></i></div></div>
    <div class="vs" id="vsBadge">VS</div>
    <div class="side e"><div class="nm" id="eName">${cfg.bossName} · 100</div><div class="hpbar"><i id="eHp"></i></div></div>
  </div>
  <div class="field" id="field">
    <canvas id="cv"></canvas>
    <div class="scr on" id="scrStart">
      <div style="text-align:center;max-width:480px;display:flex;flex-direction:column;gap:12px;align-items:center">
        <h1 style="margin:0">${cfg.title}</h1>
        <p style="margin:0;color:var(--ink2)">Pick a style or start in <strong>${mode}</strong> mode.</p>
        <div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:center">
          <button class="btn ghost" data-pick-mode="khan_kids">🌟 Khan Kids</button>
          <button class="btn ghost" data-pick-mode="dnd_prodigy">🎲 D&amp;D / Prodigy</button>
          <button class="btn ghost" data-pick-mode="street_fighter">🥊 Street Fighter</button>
        </div>
        <button class="btn" id="startBtn">Start Battle</button>
        <button class="btn ghost" id="learnBtn">📖 Learn Cards</button>
      </div>
    </div>
    <div class="learn" id="learn">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <h2 style="margin:0">Learn Cards</h2>
        <button class="btn ghost" id="learnClose">✕ Close</button>
      </div>
      <div class="lbody" id="lbody"></div>
    </div>
  </div>
  <div class="qpanel">
    <div class="qhead"><span class="qnum" id="qnum">ROUND 1</span><span class="qt" id="qt">Press Start Battle</span></div>
    <div class="qo" id="qo"></div>
    <div class="qwhy" id="qwhy"></div>
  </div>
</div>
<div id="wp"><span id="wpWord"></span> — <span id="wpHindi" style="color:var(--gold)"></span> <button id="wpClose" class="btn ghost" style="min-height:32px;padding:2px 8px">✕</button></div>
<script>
const QS=${qsJson};
const CARDS=${cardsJson};
const WM=${dictJson};
const S={mode:'${mode}',qi:0,php:100,ehp:100,streak:0,stars:0,petXp:0,qStart:performance.now(),pKind:'idle',eKind:'idle',pAnim:0,eAnim:0,shake:0,flash:0,flashCol:'#fff',hitFx:[],banner:null,bannerT:0};
const cv=document.getElementById('cv'), $=id=>document.getElementById(id);
let W=0,H=0,ctx=null;
function fit(){const f=$('field');W=f.clientWidth;H=f.clientHeight;const d=Math.min(2,devicePixelRatio||1);cv.width=Math.round(W*d);cv.height=Math.round(H*d);ctx=cv.getContext('2d');ctx.setTransform(d,0,0,d,0,0);}
addEventListener('resize',fit);
function limb(c,x1,y1,x2,y2,w,col){c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke();}
function drawFighter(cx,gy,sc,facing,kind,anim,col,acc){
  ctx.save();ctx.translate(cx,gy);ctx.scale(facing*sc,sc);
  ctx.beginPath();ctx.ellipse(0,4,34,9,0,0,7);ctx.fillStyle='rgba(0,0,0,.35)';ctx.fill();
  const lean=kind==='punch'?0.12:kind==='hit'?-0.18:Math.sin(anim*2)*0.02;
  const arm=kind==='punch'?1:kind==='hit'?-0.5:Math.sin(anim*2)*0.08;
  ctx.rotate(lean);
  limb(ctx,0,-46,-16,0,11,col);limb(ctx,0,-46,16,0,11,col);
  ctx.fillStyle=col;ctx.beginPath();ctx.roundRect(-20,-92,40,50,10);ctx.fill();
  ctx.fillStyle=acc;ctx.beginPath();ctx.roundRect(-20,-92,14,50,10);ctx.fill();
  const fx=26+arm*46,fy=-60-arm*34;
  limb(ctx,0,-86,fx,fy,10,col);
  ctx.beginPath();ctx.arc(fx,fy,8,0,7);ctx.fillStyle=acc;ctx.fill();
  ctx.beginPath();ctx.arc(2,-92,17,0,7);ctx.fillStyle='#f2c9a0';ctx.fill();
  ctx.beginPath();ctx.arc(2,-94,17.5,Math.PI,Math.PI*2);ctx.fillStyle=acc;ctx.fill();
  ctx.restore();
}
function draw(){
  if(!W)return;
  ctx.save();
  if(S.shake>0)ctx.translate((Math.random()-.5)*S.shake*9,(Math.random()-.5)*S.shake*9);
  const bg=ctx.createLinearGradient(0,0,0,H);bg.addColorStop(0,'#1a1430');bg.addColorStop(1,'#0e0b1c');
  ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
  const gy=H*0.80;ctx.fillStyle='#241d3d';ctx.fillRect(0,gy,W,H-gy);
  const sc=Math.min(W/460,H/300)*1.1;
  drawFighter(W*0.30,gy,sc,1,S.pKind,S.pAnim,'#3b82f6','#22d3ee');
  drawFighter(W*0.70,gy,sc,-1,S.eKind,S.eAnim,'#7c3aed','#f43f5e');
  S.hitFx.forEach(p=>{ctx.save();ctx.globalAlpha=Math.max(0,p.life);ctx.fillStyle=p.c;ctx.beginPath();ctx.arc(p.x+(1-p.life)*p.vx,p.y+(1-p.life)*p.vy,4*p.life+1,0,7);ctx.fill();ctx.restore();});
  ctx.restore();
  if(S.banner&&S.bannerT>0){ctx.save();ctx.globalAlpha=Math.min(1,S.bannerT);ctx.textAlign='center';ctx.font='900 36px sans-serif';ctx.fillStyle='#fbbf24';ctx.fillText(S.banner,W/2,H*0.28);ctx.restore();}
}
let last=performance.now();
function loop(now){
  const dt=Math.min(50,now-last)/1000;last=now;
  S.pAnim+=dt;S.eAnim+=dt;
  if(S.pKind!=='idle'&&S.pAnim>0.4)S.pKind='idle';
  if(S.eKind!=='idle'&&S.eAnim>0.4)S.eKind='idle';
  if(S.shake>0)S.shake=Math.max(0,S.shake-dt*3);
  if(S.bannerT>0)S.bannerT=Math.max(0,S.bannerT-dt);
  S.hitFx.forEach(p=>p.life-=dt*1.8);S.hitFx=S.hitFx.filter(p=>p.life>0);
  draw();requestAnimationFrame(loop);
}
function showQ(){
  if(S.qi>=QS.length){S.qi=0;S.ehp=100;}
  const q=QS[S.qi];S.qStart=performance.now();
  $('qnum').textContent=(S.mode==='khan_kids'?'STAR ':'ROUND ')+(S.qi+1);$('qt').textContent=q.q;
  const box=$('qo');box.innerHTML='';$('qwhy').className='qwhy';
  q.o.forEach((opt,i)=>{
    const b=document.createElement('button');b.className='qop';b.textContent=opt;
    b.onclick=()=>{
      const ok=i===q.a;const dtMs=performance.now()-S.qStart;
      [...box.children].forEach((n,idx)=>{n.classList.add('dead');if(idx===q.a)n.classList.add('ok');else if(idx===i)n.classList.add('no');});
      if(ok){
        S.streak++;
        if(S.mode==='khan_kids'){
          S.stars+=1;S.pKind='punch';S.pAnim=0;S.banner='⭐ +1 STAR!';S.bannerT=0.9;
          for(let k=0;k<14;k++)S.hitFx.push({x:W*0.5,y:H*0.5,vx:(Math.random()-.5)*100,vy:(Math.random()-.5)*100,life:1,c:'#fbbf24'});
        }else if(S.mode==='dnd_prodigy'){
          const dice=q.difficulty==='hard'?'4d10':q.difficulty==='medium'?'2d8':'1d6';
          const dmg=q.difficulty==='hard'?32:q.difficulty==='medium'?22:14;
          S.ehp=Math.max(0,S.ehp-dmg);S.petXp+=10+S.streak*5;
          S.pKind='punch';S.eKind='hit';S.pAnim=0;S.eAnim=0;S.shake=0.5;
          S.banner='🎲 '+dice+' → -'+dmg+' HP!';S.bannerT=0.95;
          for(let k=0;k<14;k++)S.hitFx.push({x:W*0.66,y:H*0.55,vx:(Math.random()-.5)*90,vy:(Math.random()-.5)*90,life:1,c:'#38bdf8'});
        }else{
          const mult=Math.min(3.0,1.0+S.streak*0.25+(dtMs<=4000?0.5:0));
          const dmg=Math.round(18*mult);
          S.ehp=Math.max(0,S.ehp-dmg);S.pKind='punch';S.eKind='hit';S.pAnim=0;S.eAnim=0;S.shake=0.8;
          S.banner=S.streak>=2?S.streak+'x COMBO! ('+mult.toFixed(1)+'x)':'HIT!';S.bannerT=0.9;
          for(let k=0;k<16;k++)S.hitFx.push({x:W*0.66,y:H*0.55,vx:(Math.random()-.5)*110,vy:(Math.random()-.5)*110,life:1,c:'#fbbf24'});
        }
      }else{
        S.streak=0;
        if(S.mode==='khan_kids'){
          S.banner='GOOD TRY! USE CLUE';S.bannerT=0.9;
        }else{
          S.php=Math.max(0,S.php-15);S.eKind='punch';S.pKind='hit';S.pAnim=0;S.eAnim=0;S.shake=0.8;S.banner='GUARD! USE HINT';S.bannerT=0.9;
        }
      }
      $('pHp').style.width=S.php+'%';$('eHp').style.width=S.ehp+'%';
      $('vsBadge').textContent=S.mode==='khan_kids'?'⭐ '+S.stars:S.mode==='dnd_prodigy'?'XP '+S.petXp:'VS';
      $('qwhy').className='qwhy show '+(ok?'ok':'no');$('qwhy').textContent=q.w;
      setTimeout(()=>{S.qi++;showQ();},1100);
    };
    box.appendChild(b);
  });
}
document.querySelectorAll('[data-pick-mode]').forEach(b=>{b.onclick=()=>{S.mode=b.getAttribute('data-pick-mode');$('scrStart').classList.remove('on');showQ();};});
$('startBtn').onclick=()=>{$('scrStart').classList.remove('on');showQ();};
$('learnBtn').onclick=()=>{$('lbody').innerHTML=CARDS.map(c=>'<div class="card" onclick="this.classList.toggle(\\'open\\')"><div><strong>'+c.c+'</strong></div><div>'+c.q+'</div><div class="ca">'+c.a+'</div></div>').join('');$('learn').classList.add('on');};
$('learnClose').onclick=()=>$('learn').classList.remove('on');
$('wpClose').onclick=()=>$('wp').classList.remove('up');
fit();requestAnimationFrame(loop);
</script>
</body>
</html>`;
}
