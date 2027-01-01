#pragma once
#include <Arduino.h>

// Static portal shell in flash. Dynamic values come from /api/state and /api/words.
static const char PORTAL_HTML[] PROGMEM = R"HTML(<!doctype html>
<html lang="de"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kito Einstellungen</title>
<style>
:root{--bg:#102033;--card:#18304a;--ink:#f4f7fb;--muted:#b7c6d6;--acc:#ffbf3c;--on:#3ecf8e;--off:#2a415c}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:560px;margin:auto;padding:16px}
h1{font-size:1.4rem;margin:8px 0 4px}h2{font-size:1.1rem;margin:0 0 8px}
p,label{color:var(--muted)}
.card{background:var(--card);border-radius:16px;padding:14px;margin:12px 0}
input[type=text],input[type=password],input[type=number],select{width:100%;padding:10px;border-radius:10px;border:0;margin:4px 0 10px;font-size:1rem}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{border:0;border-radius:999px;padding:8px 12px;background:var(--off);color:var(--ink);font-weight:700}
.chip.on{background:var(--on);color:#062016}
.row{display:flex;gap:8px;flex-wrap:wrap}
button.act{background:var(--acc);color:#2a1c00;border:0;border-radius:12px;padding:12px 16px;font-weight:800;font-size:1rem}
button.sec{background:#2a415c;color:white;border:0;border-radius:12px;padding:10px 12px}
.hint{font-size:.92rem}
.count{font-size:1.15rem;color:var(--acc);font-weight:800}
.ops label{display:inline-flex;gap:6px;align-items:center;margin:6px 10px 6px 0;color:var(--ink)}
</style></head><body><main>
<h1>Kito</h1>
<p>WLAN und Lernstand einstellen. Gespeicherte Daten bleiben, bis du sie hier änderst.</p>
<form id="f" method="POST" action="/save">
<section class="card">
<h2>WLAN</h2>
<label>Netzwerkname (SSID)<input name="ssid" id="ssid" type="text" maxlength="63" autocomplete="off"></label>
<label>Passwort<input name="pass" id="pass" type="password" maxlength="63" placeholder="leer lassen = unverändert" autocomplete="new-password"></label>
<p class="hint">Ein leeres Passwortfeld überschreibt das gespeicherte Passwort nicht.</p>
</section>
<section class="card">
<h2>Lesen</h2>
<p class="hint">Tippe die Einheiten an, die dein Kind schon kann. Die Reihenfolge ist frei.</p>
<div class="row">
<button type="button" class="sec" id="allOn">alle an</button>
<button type="button" class="sec" id="allOff">alle aus</button>
</div>
<p>Vokale</p><div class="chips" data-g="v"></div>
<p>Doppellaute</p><div class="chips" data-g="d"></div>
<p>Umlaute</p><div class="chips" data-g="u"></div>
<p>Konsonanten</p><div class="chips" data-g="k"></div>
<p>Weitere</p><div class="chips" data-g="w"></div>
<input type="hidden" name="units" id="units">
<p>Silben pro Wort</p>
<div class="row">
<label>min<input name="smin" id="smin" type="number" min="1" max="4" value="2"></label>
<label>max<input name="smax" id="smax" type="number" min="1" max="4" value="3"></label>
</div>
<label>Silbenlänge
<select name="sart" id="sart">
<option value="0">kurz (Ma, O, Schu)</option>
<option value="1" selected>mittel (auch Mal, Tisch)</option>
<option value="2">lang (auch Blu, Stra)</option>
</select></label>
<label>Quatschwörter
<select name="quat" id="quat">
<option value="0">aus</option>
<option value="1" selected>ein bisschen</option>
<option value="2">viel</option>
<option value="3">nur Quatschwörter</option>
</select></label>
<p class="count" id="count">… Wörter passen</p>
<p class="hint">Ein Wort zählt, wenn jede Silbe nur angeschaltete Einheiten nutzt. SCH, CH, AU, EI und EU gelten als eine Einheit. IE ist I+E.</p>
</section>
<section class="card">
<h2>Mathe</h2>
<label>Zahlenraum
<select name="mmax" id="mmax">
<option>5</option><option selected>10</option><option>20</option><option>50</option><option>100</option>
</select></label>
<div class="ops">
<label><input type="checkbox" name="plus" id="plus" checked> +</label>
<label><input type="checkbox" name="minus" id="minus" checked> −</label>
<label><input type="checkbox" name="mal" id="mal"> ·</label>
<label><input type="checkbox" name="div" id="div"> :</label>
<label><input type="checkbox" name="ohne0" id="ohne0" checked> ohne Null</label>
<label><input type="checkbox" name="zehn" id="zehn" checked> Zehnerübergang</label>
</div>
<p class="hint">Mindestens eine Rechenart muss an bleiben.</p>
</section>
<button class="act" type="submit">Speichern</button>
</form>
</main>
<script>
const UNITS=["O","I","U","A","E","AU","EI","EU","Ü","Ö","Ä","M","L","S","W","R","F","N","T","H","D","SCH","K","Z","P","G","J","CH","B","C","Q","V","X","Y","ß"];
const GROUPS={v:[0,1,2,3,4],d:[5,6,7],u:[8,9,10],k:[11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28],w:[29,30,31,32,33,34]};
const VOW=new Set([0,1,2,3,4,5,6,7,8,9,10]);
let mask=0n, words=[];
function bit(i){return 1n<<BigInt(i)}
function render(){
  for(const [g,ids] of Object.entries(GROUPS)){
    const box=document.querySelector('.chips[data-g="'+g+'"]');
    box.innerHTML='';
    ids.forEach(i=>{
      const b=document.createElement('button');
      b.type='button'; b.className='chip'+((mask&bit(i))?' on':''); b.textContent=UNITS[i];
      b.onclick=()=>{mask^=bit(i); sync();};
      box.appendChild(b);
    });
  }
}
function fold(s){return s.replace(/ä/g,'Ä').replace(/ö/g,'Ö').replace(/ü/g,'Ü').toUpperCase()}
function unitsOf(syl){
  const s=fold(syl); const out=[]; let i=0;
  while(i<s.length){
    if(s.startsWith('SCH',i)){out.push(21); i+=3; continue}
    if(s.startsWith('CH',i)){out.push(27); i+=2; continue}
    if(s.startsWith('AU',i)){out.push(5); i+=2; continue}
    if(s.startsWith('EI',i)){out.push(6); i+=2; continue}
    if(s.startsWith('EU',i)){out.push(7); i+=2; continue}
    const id=UNITS.indexOf(s[i]==='SS'?'ß':s[i]);
    if(id<0) return null; out.push(id); i++;
  }
  return out;
}
function artOf(syl){
  const u=unitsOf(syl); if(!u) return 9;
  const nuc=u.findIndex(x=>VOW.has(x));
  if(nuc<0) return 2;
  if(u.filter(x=>VOW.has(x)).length!==1) return 2;
  let coda=u.length-nuc-1;
  if(coda>0 && u[nuc+1]===19) coda--;
  const onset=nuc;
  if(onset<=1 && coda===0) return 0;
  if(onset<=1 && coda<=1) return 1;
  return 2;
}
function passt(w){
  const parts=w.split('-');
  const smin=+sminEl.value, smax=+smaxEl.value, art=+sart.value;
  if(parts.length<smin || parts.length>smax) return false;
  for(const syl of parts){
    const u=unitsOf(syl); if(!u) return false;
    for(const id of u) if(!(mask&bit(id))) return false;
    if(artOf(syl)>art) return false;
  }
  return true;
}
const sminEl=document.getElementById('smin');
const smaxEl=document.getElementById('smax');
const sart=document.getElementById('sart');
function sync(){
  document.getElementById('units').value=mask.toString();
  render();
  const n=words.filter(passt).length;
  document.getElementById('count').textContent=n+' Wörter passen';
}
document.getElementById('allOn').onclick=()=>{mask=(1n<<35n)-1n; sync();};
document.getElementById('allOff').onclick=()=>{mask=0n; sync();};
['smin','smax','sart'].forEach(id=>document.getElementById(id).addEventListener('input', sync));
async function boot(){
  const st=await (await fetch('/api/state')).json();
  document.getElementById('ssid').value=st.ssid||'';
  mask=BigInt(st.units);
  sminEl.value=st.smin; smaxEl.value=st.smax; sart.value=st.sart;
  document.getElementById('quat').value=st.quat;
  document.getElementById('mmax').value=st.mmax;
  plus.checked=!!st.plus; minus.checked=!!st.minus; mal.checked=!!st.mal; div.checked=!!st.div;
  ohne0.checked=!!st.ohne0; zehn.checked=!!st.zehn;
  const txt=await (await fetch('/api/words')).text();
  words=txt.trim().split('\n').filter(Boolean);
  sync();
}
boot();
</script>
</body></html>
)HTML";

static const char PORTAL_OK[] PROGMEM =
  "<!doctype html><html lang=de><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">"
  "<body style=\"font-family:sans-serif;padding:18px;background:#102033;color:#f4f7fb\">"
  "<h2>Gespeichert</h2><p>Kito übernimmt die Einstellungen.</p></body></html>";
