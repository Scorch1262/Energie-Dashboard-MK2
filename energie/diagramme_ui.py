"""Anzeige der eigenen MQTT-Diagramme in den Seiten Solar und Wärmepumpe (unter dem Verlauf).

Wird als Baustein in die Unterseiten eingesetzt (Platzhalter __DIAGRAMME__) und holt die Daten
vom Energie-Dashboard (/api/diagramme). Alles in einer eigenen Funktion – keine globalen Namen.
"""

SNIPPET = r"""
<div id="edDia" data-bereich="__BEREICH__"></div>
<style>
#edDia .edd-pan{margin-top:14px}
#edDia .edd-rng button{background:transparent;border:1px solid var(--line2,#26313b);color:var(--dim,#8796a3);padding:3px 9px;font-family:var(--mono,monospace);font-size:11px;cursor:pointer;margin-left:4px}
#edDia .edd-rng button.on{color:var(--txt,#e6edf3);border-color:var(--amber,#f5a524)}
#edDia .edd-lg{display:flex;flex-wrap:wrap;gap:6px 16px;padding:10px 16px 0;font-family:var(--mono,monospace);font-size:11.5px;color:var(--dim,#8796a3)}
#edDia .edd-lg span{cursor:pointer;user-select:none}#edDia .edd-lg span.off{opacity:.35;text-decoration:line-through}
#edDia .edd-lg i{display:inline-block;width:10px;height:3px;margin-right:6px;vertical-align:middle}
#edDia .edd-lg b{color:var(--txt,#e6edf3);font-weight:500;margin-left:6px}
#edDia .edd-cw{position:relative;height:230px;padding:6px 10px 10px}
#edDia canvas{width:100%;height:100%;display:block}
#edDia .edd-tip{position:absolute;pointer-events:none;background:rgba(11,14,17,.95);border:1px solid var(--line2,#26313b);padding:7px 9px;font-family:var(--mono,monospace);font-size:11px;display:none;white-space:nowrap;z-index:5}
</style>
<script>
(function(){
  const box=document.getElementById('edDia'); if(!box) return;
  const BER=box.dataset.bereich; let H=24, DATA=[], AUS={};
  try{ H=Number(localStorage.getItem('edd_h_'+BER))||24; AUS=JSON.parse(localStorage.getItem('edd_aus_'+BER)||'{}'); }catch(e){}
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const nf=(v,d)=>v==null||isNaN(v)?'–':Number(v).toLocaleString('de-DE',{minimumFractionDigits:d,maximumFractionDigits:d});
  const dez=v=>Math.abs(v)>=100?0:Math.abs(v)>=10?1:2;
  function bauen(){
    if(!DATA.length){ box.innerHTML=''; return; }
    box.innerHTML=DATA.map((d,i)=>`<div class="panel edd-pan"><div class="ph"><b>${esc(d.titel)}</b>
        <span class="r edd-rng">${[1,6,12,24,48,72].map(h=>`<button data-h="${h}" class="${h===H?'on':''}">${h} h</button>`).join('')}</span></div>
      <div class="edd-lg">${d.serien.map((s,j)=>`<span data-k="${d.id}:${j}" class="${AUS[d.id+':'+j]?'off':''}" title="${esc(s.topic)}${s.fehler?' – '+esc(s.fehler):''}"><i style="background:${s.farbe}"></i>${esc(s.name)}<b>${s.aktuell==null?'–':nf(s.aktuell,dez(s.aktuell))+(s.einheit?' '+esc(s.einheit):'')}</b></span>`).join('')}</div>
      <div class="edd-cw"><canvas id="edd_c${i}"></canvas><div class="edd-tip" id="edd_t${i}"></div></div></div>`).join('');
    box.querySelectorAll('.edd-rng button').forEach(b=>b.onclick=()=>{ H=Number(b.dataset.h); try{ localStorage.setItem('edd_h_'+BER,H); }catch(e){} laden(); });
    box.querySelectorAll('.edd-lg span').forEach(sp=>sp.onclick=()=>{ AUS[sp.dataset.k]=!AUS[sp.dataset.k]; try{ localStorage.setItem('edd_aus_'+BER,JSON.stringify(AUS)); }catch(e){} bauen(); });
    DATA.forEach((d,i)=>zeichnen(d,i));
    hoeheMelden();
  }
  function zeichnen(d,i){
    const cv=document.getElementById('edd_c'+i), tip=document.getElementById('edd_t'+i); if(!cv) return;
    const r=cv.getBoundingClientRect(), dpr=window.devicePixelRatio||1; const W=r.width, Hh=r.height; if(W<10) return;
    cv.width=W*dpr; cv.height=Hh*dpr; const c=cv.getContext('2d'); c.setTransform(dpr,0,0,dpr,0,0);
    const x1=Date.now()/1000, x0=x1-H*3600;
    const ser=d.serien.map((s,j)=>({s,j,aus:AUS[d.id+':'+j]})).filter(o=>!o.aus);
    // je Einheit eine eigene Skala: erste Einheit links, weitere rechts (jeweils eigene Achse in Linienfarbe)
    const EH=[]; ser.forEach(o=>{ if(!EH.includes(o.s.einheit||'')) EH.push(o.s.einheit||''); });
    const SK={}; EH.forEach(e=>{ let lo=Infinity,hi=-Infinity; ser.filter(o=>(o.s.einheit||'')===e).forEach(o=>o.s.punkte.forEach(p=>{ lo=Math.min(lo,p[1]); hi=Math.max(hi,p[1]); }));
      if(isFinite(lo)){ if(hi-lo<1e-9){ hi+=1; lo-=1; } const pad=(hi-lo)*.08; SK[e]={lo:lo-pad,hi:hi+pad}; } });
    const mitWerten=EH.filter(e=>SK[e]); const L=60, AX=58, R=12+Math.max(0,mitWerten.length-1)*AX, T=8, B=22;
    c.font='10.5px ui-monospace,Consolas,monospace'; c.fillStyle='#5d6b77';
    if(!mitWerten.length){ c.textAlign='center'; c.fillText('Noch keine Werte – ein Punkt pro Minute, sobald MQTT-Nachrichten eintreffen',W/2,Hh/2); return; }
    const X=t=>L+(W-L-R)*(t-x0)/(x1-x0), YE=e=>v=>T+(Hh-T-B)*(1-(v-SK[e].lo)/(SK[e].hi-SK[e].lo));
    c.strokeStyle='#1c242c'; c.lineWidth=1;
    for(let k=0;k<=4;k++){ const y=T+(Hh-T-B)*k/4; c.beginPath(); c.moveTo(L,y); c.lineTo(W-R,y); c.stroke(); }
    mitWerten.forEach((e,ai)=>{ const sk=SK[e], Y=YE(e); const farbe=mitWerten.length>1?(ser.find(o=>(o.s.einheit||'')===e).s.farbe):'#5d6b77';
      c.fillStyle=farbe; c.textAlign=ai===0?'right':'left'; const xa=ai===0?L-6:W-R+6+(ai-1)*AX;
      for(let k=0;k<=4;k++){ const v=sk.lo+(sk.hi-sk.lo)*k/4; c.fillText(nf(v,dez(sk.hi-sk.lo))+(e?' '+e:''),xa,Y(v)+3); } });
    c.fillStyle='#5d6b77';
    c.textAlign='center'; const schritt=[600,900,1800,3600,7200,10800,21600,43200].find(v=>(x1-x0)/v<=(W-L-R)/70)||43200, tzo=new Date().getTimezoneOffset()*60;
    for(let t=Math.ceil((x0-tzo)/schritt)*schritt+tzo;t<x1;t+=schritt){ const x=X(t); c.fillText(new Date(t*1000).toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'}),x,Hh-6); }
    ser.forEach(({s})=>{ if(!SK[s.einheit||'']) return; const Y=YE(s.einheit||''); c.strokeStyle=s.farbe; c.lineWidth=1.8; c.beginPath(); let zuvor=null;
      s.punkte.forEach(p=>{ const x=X(p[0]), y=Y(p[1]); if(zuvor!==null&&p[0]-zuvor<=300) c.lineTo(x,y); else c.moveTo(x,y); zuvor=p[0]; }); c.stroke(); });
    cv.onmousemove=e=>{ const b=cv.getBoundingClientRect(); const t=x0+(e.clientX-b.left-L)/(W-L-R)*(x1-x0); if(t<x0||t>x1){ tip.style.display='none'; return; }
      let html=new Date(t*1000).toLocaleString('de-DE',{weekday:'short',hour:'2-digit',minute:'2-digit'});
      ser.forEach(({s})=>{ let best=null,bd=1e9; for(const p of s.punkte){ const dd=Math.abs(p[0]-t); if(dd<bd){ bd=dd; best=p; } }
        html+=`<br><span style="color:${s.farbe}">■</span> ${esc(s.name)}: ${best&&bd<=600?nf(best[1],dez(best[1]))+(s.einheit?' '+esc(s.einheit):''):'–'}`; });
      tip.innerHTML=html; tip.style.display='block'; const lx=e.clientX-b.left+14; tip.style.left=Math.min(lx,W-tip.offsetWidth-4)+'px'; tip.style.top='8px'; };
    cv.onmouseleave=()=>{ tip.style.display='none'; };
  }
  function hoeheMelden(){ try{ if(window.parent!==window) window.parent.postMessage({ed_hoehe:document.documentElement.scrollHeight},'*'); }catch(e){} }
  async function laden(){ try{ const r=await fetch('/api/diagramme?bereich='+BER+'&stunden='+H,{cache:'no-store'}); DATA=(await r.json()).diagramme||[]; bauen(); }catch(e){} }
  laden(); setInterval(laden,60000); window.addEventListener('resize',()=>DATA.forEach((d,i)=>zeichnen(d,i)));
})();
</script>
"""


def snippet(bereich):
    return SNIPPET.replace("__BEREICH__", "solar" if bereich == "solar" else "heizung")
