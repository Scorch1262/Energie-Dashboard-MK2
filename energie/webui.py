"""Hauptseite des Energie-Dashboards (eine Seite, eingebettet). Design wie die übrigen
Dashboards: dunkel, Raster-Hintergrund, Amber/Teal-Akzente, Mono-Schrift für Werte.
Die Grund-Styles kommen aus der Solar-Seite, damit alle Bereiche gleich aussehen."""

from solar.webui import PAGE as _SOLAR_PAGE

_CSS = _SOLAR_PAGE.split("<style>", 1)[1].split("</style>", 1)[0]

# Bereichs-Umschalter oben auf jeder Seite (Energie · Solar · Wärmepumpe)
BEREICHE_NAV = """<style>
.bereiche{flex-basis:100%;order:-1;display:flex;gap:8px;align-items:center;margin:0 0 6px;flex-wrap:wrap}
.bereiche a{font-family:var(--mono);font-size:13.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);font-weight:600;
  border:1px solid var(--line2);background:var(--bg2);padding:10px 20px;min-height:44px;display:flex;align-items:center;gap:10px;text-decoration:none}
.bereiche a:hover{color:var(--txt);border-color:var(--line2)}
.bereiche a.on{color:var(--amber);border-color:rgba(245,165,36,.55);background:rgba(245,165,36,.08)}
.bereiche a i{font-style:normal;font-size:17px}
@media (max-width:600px){.bereiche{gap:6px}.bereiche a{flex:1;justify-content:center;padding:10px 8px;font-size:12px;letter-spacing:.08em}}
</style>
<nav class="bereiche"><a href="/" data-b="energie"><i>&#9670;</i>Energie</a><a href="/solar/" data-b="solar"><i>&#9728;</i>Solar</a><a href="/wp/" data-b="wp"><i>&#9832;</i>W&auml;rmepumpe</a></nav>
"""


# Einbettung der Bereichsseiten (Solar, Wärmepumpe) als Reiter bzw. Einstellungs-Abschnitt der
# Energie-Seite: ?eingebettet=1&teil=anzeige|einstellungen. Ohne Kopfzeile, transparenter
# Hintergrund, Höhe wird an die Energie-Seite gemeldet, Links öffnen im Hauptfenster.
EINBETTEN = r"""<style>
html.eb body{min-height:0;background:transparent;background-image:none}
html.eb .top{position:static;padding:0;background:transparent;border:0;backdrop-filter:none;-webkit-backdrop-filter:none}
html.eb .top .brand,html.eb .top .chips,html.eb .top .spacer,html.eb .top .bereiche,html.eb .top>style{display:none}
html.eb .top .tabs{width:100%;border-bottom:1px solid var(--line);overflow-x:auto}
html.eb main{padding:14px 0 6px;max-width:none}
html.eb .tab[data-v="set"]{display:none}
html.eb.nurset .top{display:none}
html.eb.nurset main{padding-top:0}
html.eb .eb-aus{display:none!important}
html.eb .modal{position:absolute;inset:auto 0 auto 0;top:var(--st,0px);height:var(--sh,100vh)}
</style>
<script>
(function(){
  const q=new URLSearchParams(location.search); if(!q.get('eingebettet')) return;
  const R=document.documentElement; R.classList.add('eb');
  const nurset=q.get('teil')==='einstellungen'; if(nurset) R.classList.add('nurset');
  const b=document.createElement('base'); b.target='_top'; document.head.appendChild(b);
  document.querySelectorAll('#v-set .panel').forEach(p=>{ const t=((p.querySelector('.ph b')||{}).textContent||'').trim(); if(t==='Seite'||t==='Protokoll') p.classList.add('eb-aus'); });
  function zeige(v){ const t=document.querySelector('.tab[data-v="'+v+'"]'); if(t&&!t.classList.contains('on')) t.click(); }
  setTimeout(()=>{ if(nurset) zeige('set'); else if(location.hash.slice(1)==='set'||!location.hash) zeige('ov'); },0);
  let last=0; function melden(){ const h=Math.ceil(document.body.offsetHeight)+4; if(Math.abs(h-last)>2){ last=h; parent.postMessage({ed_hoehe:h,ed_id:q.get('id')||''},'*'); } }
  try{ new ResizeObserver(melden).observe(document.body); }catch(e){} setInterval(melden,700); window.addEventListener('load',melden);
  window.addEventListener('message',e=>{ const d=e.data||{}; if(d.ed_sicht){ R.style.setProperty('--st',d.top+'px'); R.style.setProperty('--sh',d.h+'px'); } });
})();
</script>
"""

PAGE = r"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0b0e11">
<title>__TITLE__</title>
<meta name="apple-mobile-web-app-title" content="__TITLE__">
<meta name="mobile-web-app-capable" content="yes">
<link rel="icon" type="image/png" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="apple-touch-icon" sizes="152x152" href="icon-152.png">
<link rel="apple-touch-icon" sizes="167x167" href="icon-167.png">
<link rel="apple-touch-icon" sizes="180x180" href="icon-180.png">
<link rel="manifest" href="manifest.webmanifest">
<style>
/*__CSS__*/
/* ---- Energie-Seite ---- */
.f input[type=file]{width:100%;font-family:var(--mono);font-size:12px;color:var(--dim);background:var(--bg2);border:1px solid var(--line2);padding:4px}
.f input[type=file]::file-selector-button{background:var(--panel);border:1px solid var(--line2);color:var(--txt);padding:5px 10px;margin-right:10px;font-family:var(--mono);font-size:11.5px;cursor:pointer}
/* Reiter Diagramme: Größen wie MQTT-Dashboard-MK4 (Klein 160 / Mittel 240 / Groß 360 px) */
.dgtools{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.dgtools .rng{margin-left:0}.dgtools .seg button{flex:none;padding:5px 9px}.dgtools .sel2{width:auto;min-width:150px;padding:5px 8px}
#dgBox .dggrp{margin-top:18px}
.dggh{display:flex;align-items:center;gap:10px;font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);margin:0 0 2px 2px}
.dggh i{width:10px;height:10px;display:inline-block}.dggh span{color:var(--mute);letter-spacing:.04em;text-transform:none;font-family:var(--mono)}
.dgcharts{display:flex;flex-wrap:wrap;margin:0 -7px}
.dgc{width:calc(100% - 14px);margin:7px}
.cols-2 .dgc{width:calc(50% - 14px)}.cols-3 .dgc{width:calc(33.333% - 14px)}.cols-4 .dgc{width:calc(25% - 14px)}
@media(max-width:1500px){.cols-4 .dgc{width:calc(33.333% - 14px)}}
@media(max-width:1150px){.cols-3 .dgc,.cols-4 .dgc{width:calc(50% - 14px)}}
@media(max-width:760px){.cols-2 .dgc,.cols-3 .dgc,.cols-4 .dgc{width:calc(100% - 14px)}}
.dgc .ph b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.dgc .bdg{font-family:var(--mono);font-size:10px;padding:1px 7px;border:1px solid var(--line2);color:var(--dim);white-space:nowrap}
.dgc .ph .r{display:flex;gap:4px;flex:none}.dgc .ph .r button{background:transparent;border:1px solid transparent;color:var(--mute);cursor:pointer;padding:1px 6px;font-size:12px}
.dgc .ph .r button:hover{color:var(--amber);border-color:var(--line2)}
.dglg{display:flex;flex-wrap:wrap;gap:6px;padding:10px 12px 0}
.dglg span{display:inline-flex;align-items:center;max-width:100%;background:var(--bg2);border:1px solid var(--line);padding:4px 8px;font-family:var(--mono);font-size:11px;color:var(--dim);cursor:pointer;user-select:none}
.dglg span.off{opacity:.35;text-decoration:line-through}.dglg span.err{border-color:rgba(242,109,109,.5)}
.dglg i{width:10px;height:3px;margin-right:7px;flex:none}.dglg em{font-style:normal;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-right:8px}
.dglg b{color:var(--txt);font-weight:500;white-space:nowrap}
.dgbx{position:relative;margin:4px 10px 10px;height:240px}.dgbx.h-s{height:160px}.dgbx.h-l{height:360px}
.dgbx canvas{position:absolute;left:0;top:0;width:100%;height:100%;cursor:crosshair}
.dgbx .leer{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:var(--mono);font-size:11px;color:var(--mute);pointer-events:none;text-align:center;padding:0 20px}
.dgmod{position:fixed;inset:0;background:rgba(5,7,9,.72);z-index:50;display:none;align-items:flex-start;justify-content:center;overflow-y:auto;padding:40px 14px}
.dgmod.on{display:flex}.dgdlg{width:100%;max-width:1100px}
#deSer td{padding-right:6px}#deSer select{width:100%;background:var(--bg2);border:1px solid var(--line2);padding:6px;font-family:var(--mono);font-size:12px}
#deSer input[type=color],#rdGr input[type=color]{width:42px;height:30px;padding:1px;background:var(--bg2);border:1px solid var(--line2)}
.dgleer{padding:30px 20px;text-align:center;color:var(--dim);font-size:13px;line-height:1.7}
.hz2{grid-template-columns:minmax(0,1fr) minmax(0,1fr);margin-top:14px;align-items:stretch}
.hz2>.panel{display:flex;flex-direction:column}
.hz2>.panel>.pb{flex:1}
.hz2>.panel:only-child,.hz2>.panel.voll{grid-column:1/-1}
@media (max-width:1000px){.hz2{grid-template-columns:1fr}}
.sankey svg{width:100%;height:auto;display:block}
.sksol{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;padding:0 16px 12px}
.sksol .it{border:1px solid var(--line);border-left:3px solid #f5a524;padding:8px 12px;background:rgba(245,165,36,.04)}
.sksol .it .k{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.sksol .it .v{font-family:var(--mono);font-size:18px;margin:2px 0}
.sksol .it .d{font-size:11.5px;color:var(--muted)}
.sk-l{font-family:var(--mono);font-size:11.5px;fill:var(--txt)}
.sk-v{font-family:var(--mono);font-size:11px;fill:var(--dim)}
.sk-b{transition:opacity .15s}.sk-b:hover{opacity:.85!important}
.schema svg{width:100%;height:auto;display:block;max-height:430px}
.meter rect{fill:var(--bg2);stroke:var(--line2);stroke-width:1.5}
.meter text{font-family:var(--mono);font-size:10px;fill:var(--dim);text-anchor:middle;letter-spacing:.1em}
.jn{fill:var(--line2)}
.mix{display:flex;height:9px;background:var(--bg2);overflow:hidden;min-width:140px;border:1px solid var(--line)}
.mix i{display:block;height:100%}
.sw2{display:inline-block;width:9px;height:9px;margin-right:6px;vertical-align:middle}
.kpi .l .tn{max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tk .v{font-family:var(--mono);font-size:34px;margin:6px 0 2px}
.tk .v small{font-size:14px;color:var(--dim);margin-left:4px}
.tk .nm{font-size:16px;font-weight:600;letter-spacing:.02em}
.tk .art{font-family:var(--mono);font-size:11px;color:var(--dim)}
.zone{display:grid;grid-template-columns:minmax(0,1fr) minmax(90px,170px) 54px 64px;gap:10px;align-items:center;padding:7px 0;border-bottom:1px solid rgba(38,49,59,.6);font-size:12.5px}
.zone:last-child{border-bottom:0}
.zone .vb{height:7px;background:var(--bg2);position:relative;border:1px solid var(--line)}
.zone .vb i{position:absolute;left:0;top:0;bottom:0;background:var(--amber)}
.zone b{font-family:var(--mono);font-weight:500;text-align:right}
.zone small{font-family:var(--mono);color:var(--dim);text-align:right}
.ms{border:1px solid var(--line);background:var(--bg2);padding:12px 14px;margin-bottom:10px;position:relative}
.ms.off{opacity:.62}
/* v2.0.0: Messstellen in klar getrennten Bereichen */
.msp{margin-top:18px;border-left:3px solid var(--msc,#f5a524)}
.msp>.ph{background:linear-gradient(90deg,color-mix(in srgb,var(--msc,#f5a524) 14%,transparent),transparent 70%)}
.msp>.ph b{color:var(--msc,#f5a524)}
.msp>.ph .nr{display:inline-block;min-width:22px;height:22px;line-height:22px;text-align:center;border:1px solid var(--msc,#f5a524);color:var(--msc,#f5a524);font-family:var(--mono);font-size:11px;margin-right:10px}
.msp .msd{font-size:12px;color:var(--mute);margin:0 0 12px;line-height:1.5}
.msp .ms{border-left:2px solid color-mix(in srgb,var(--msc,#f5a524) 55%,transparent)}
.msp .leer{font-size:12px;color:var(--mute);padding:6px 0 4px}
.ms .hd{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.ms .hd input[type=text]{background:var(--panel);border:1px solid var(--line2);padding:6px 9px;font-family:var(--mono);font-size:13px;outline:none;color:var(--txt);width:230px}
.ms .hd .ds{font-size:11.5px;color:var(--mute);flex:1;min-width:180px}
.ms .live{font-family:var(--mono);font-size:12.5px;text-align:right;min-width:170px}
.ms .live small{display:block;color:var(--mute);font-size:10.5px}
.ms .form{grid-template-columns:repeat(auto-fill,minmax(190px,1fr))}
.tper input[type=date],.row input[type=date]{background:var(--bg2);border:1px solid var(--line2);padding:5px 8px;color:var(--txt);font-family:var(--mono);font-size:12.5px;color-scheme:dark;outline:none}
.tper{border:1px solid var(--line);border-left:3px solid var(--line2);padding:6px 12px 10px;margin:10px 0;background:rgba(255,255,255,.012)}
.tper .tph{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:4px 0 6px}.tper .tph b{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.tper .rl{font-size:12px}.tper .tpg{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--amber);margin:12px 0 2px;opacity:.85}
.tper select{background:var(--bg2);border:1px solid var(--line2);padding:5px 8px;color:var(--txt);font-family:var(--mono);font-size:12px;width:auto!important;display:inline-block}.tper .tp-sum{font-family:var(--mono);font-size:11.5px;color:var(--amber);margin-top:6px}
.f select,.ms select,.sel2{width:100%;max-width:100%;min-width:0;box-sizing:border-box;background:var(--panel);border:1px solid var(--line2);padding:8px 9px;font-family:var(--mono);font-size:12.5px;outline:none;color:var(--txt)}
.ms .f input[type=text],.ms .f input[type=number]{background:var(--panel)}
.topics{max-height:360px;overflow:auto;margin-top:10px}
.topics td{cursor:pointer}.topics tr:hover td{background:rgba(45,212,191,.06)}
.topics td.w{font-family:var(--mono);color:var(--dim);max-width:380px;overflow:hidden;text-overflow:ellipsis;text-align:left}
.hl{color:var(--teal)}
.hint{font-size:12px;color:var(--amber);font-family:var(--mono);line-height:1.6}
.small{font-size:11px;color:var(--mute);font-family:var(--mono)}
.tbl td.l{text-align:left;font-family:var(--sans)}
.span2{grid-column:span 2}
.ebf{width:100%;border:0;display:block;height:700px;background:transparent}
.snav{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:14px;border-bottom:1px solid var(--line);padding-bottom:10px}
.snav button{background:var(--bg2);border:1px solid var(--line2);color:var(--dim);padding:8px 14px;cursor:pointer;font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase}
.snav button:hover{color:var(--txt)}
.snav button.on{color:var(--amber);border-color:var(--amber);background:rgba(245,165,36,.08)}
.sset{display:none}.sset.on{display:block}
.schema svg{max-height:calc(100vh - 190px)!important}
#schema{display:block;width:100%;height:auto;max-height:calc(100vh - 190px);min-height:300px}
#schema .ln{stroke-width:4}
#schema .fl{stroke-width:4.5;stroke-dasharray:7 11;animation:dashS 1.44s linear infinite;animation-delay:var(--ph,0ms)}
#schema .fl.rev{animation-direction:reverse}
#schema .virt circle{stroke-dasharray:5 4}
#schema .anb rect{fill:#0b0f13;stroke:#26313b;stroke-width:1.5}
#schema .anb text{font-family:ui-monospace,Consolas,monospace}
#schema .anb .ak{font-size:8.5px;fill:#5d6b77;letter-spacing:.08em}
#schema .anb .an{font-size:11px;fill:#c9d3dc}
#schema .anb .av{font-size:12.5px;fill:#8796a3}
#schema .anb .ap{font-size:10px;fill:#8796a3}
@keyframes dashS{to{stroke-dashoffset:-36}}  /* genau 2 Strichperioden (7+11) je Durchlauf -> kein Sprung am Schleifenende */
#schema .node circle{stroke-width:2}
.stale{color:var(--amber)!important}
@media (max-width:600px){.zone{grid-template-columns:minmax(0,1fr) 80px 46px}.zone small{display:none}.span2{grid-column:auto}.ms .hd input[type=text]{width:100%}}
</style>
</head>
<body>
<header class="top">
  <div class="brand">
    <div class="logo"><i></i></div>
    <div style="min-width:0">
      <h1 id="title">__TITLE__</h1>
      <div class="sub" id="sub">Energie im Haus · warte auf Daten …</div>
    </div>
    <span class="ver">v__VERSION__</span>
  </div>
  <div class="spacer"></div>
  <div class="chips">
    <div class="chip" id="chSo"><span class="dot" id="dSo"></span>Solar</div>
    <div class="chip" id="chWp"><span class="dot" id="dWp"></span>Wärmepumpe</div>
    <div class="chip" id="chMq"><span class="dot" id="dMq"></span>MQTT</div>
  </div>
  <nav class="tabs">
    <button class="tab on" data-v="ov">Übersicht</button>
    <button class="tab" data-v="ko">Kosten</button>
    <button class="tab" data-v="so">Solar</button>
    <button class="tab" data-v="hz">Heizung</button>
    <button class="tab" data-v="dg">Diagramme</button>
    <button class="tab" data-v="set">Einstellungen</button>
  </nav>
</header>

<main>
<div class="banner" id="banner"></div>

<!-- ================= Übersicht ================= -->
<section class="view on" id="v-ov">
  <div class="grid kpis">
    <div class="panel kpi"><div class="l"><i style="background:#f5a524"></i>PV</div><div class="v" id="kPv">–</div><div class="s" id="kPvS"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#2dd4bf"></i>Haushalt</div><div class="v" id="kHaus">–</div><div class="s" id="kHausS"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#fb923c"></i>Wärmepumpe</div><div class="v" id="kWp">–</div><div class="s" id="kWpS"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#a78bfa"></i>Speicher</div><div class="v" id="kAkku">–</div><div class="s" id="kAkkuS"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#60a5fa"></i>Netz</div><div class="v" id="kNetz">–</div><div class="s" id="kNetzS"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#60a5fa"></i><span class="tn" id="kT1L">Tarif Haushalt</span></div><div class="v" id="kT1">–</div><div class="s" id="kT1S"></div></div>
    <div class="panel kpi"><div class="l"><i style="background:#f472b6"></i><span class="tn" id="kT2L">Tarif Wärmepumpe</span></div><div class="v" id="kT2">–</div><div class="s" id="kT2S"></div></div>
  </div>

  <div class="panel" style="margin-top:14px"><div class="ph"><b>Anlagenschema</b><span class="r" id="schemaInfo">Messkonzept 8</span></div>
    <div class="pb schema"><svg id="schema" viewBox="0 0 1000 480" preserveAspectRatio="xMidYMin meet"></svg></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Energiefluss · woher → wohin</b><span class="r"><span class="small" id="skStand" style="margin-right:10px"></span><span class="seg" id="skMode"><button data-m="jetzt" class="on">Jetzt</button><button data-m="heute">Heute</button></span></span></div>
    <div class="pb sankey" id="sankey"><div class="empty">warte auf Daten …</div></div>
    <div class="sksol" id="skSolar"></div>
    <div class="legend" id="skLeg"></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Bereiche · wer verbraucht was, woher kommt der Strom?</b><span class="r" id="bereichInfo"></span></div>
    <div class="pb" style="overflow-x:auto"><table class="tbl" id="bereiche"></table></div>
  </div>

  <div class="panel" style="margin-top:14px"><div class="ph"><b>Verlauf</b><div class="rng" id="rngV"><button data-h="1">1 h</button><button data-h="6">6 h</button><button data-h="12">12 h</button><button data-h="24" class="on">24 h</button><button data-h="48">48 h</button><button data-h="72">72 h</button></div></div>
    <div class="legend lgsw" id="lgV" style="padding-top:10px"></div>
    <div class="pb" style="padding-top:0"><div class="chartwrap"><canvas id="cvV"></canvas><div class="tip" id="tipV"></div></div></div>
  </div>

  <div class="grid cols3">
    <div class="panel"><div class="ph"><b>Herkunft der Werte</b></div><div class="pb"><dl class="kv" id="herkunft"></dl><div class="hint" id="hinweise" style="margin-top:10px"></div></div></div>
    <div class="panel"><div class="ph"><b>Automatik Speicher</b><span class="r"><a href="#so">Solar → Steuerung</a></span></div><div class="pb"><dl class="kv" id="auto"></dl><div class="note" id="autoNote"></div></div></div>
  </div>
</section>

<!-- ================= Kosten (mit Verbrauch) ================= -->
<section class="view" id="v-ko">

  <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(290px,1fr))" id="tKarten"></div>

  <div class="panel" style="margin-top:14px"><div class="ph"><b>Verbrauch · Zeitraum</b><div class="rng" id="rngB"><button data-z="heute" class="on">Heute</button><button data-z="gestern">Gestern</button><button data-z="monat">Monat</button><button data-z="vormonat">Vormonat</button><button data-z="jahr">Jahr</button></div></div></div>
  <div class="grid kpis" style="margin-top:14px" id="bKpis"></div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Verbrauch je Bereich</b><span class="r" id="bInfo"></span></div>
    <div class="pb" style="overflow-x:auto"><table class="tbl" id="bTab"></table>
    <div class="note">Netzkosten = Netzbezug × Arbeitspreis des Vertrags im Augenblick des Bezugs (ohne Grundpreis). „Vermieden“ = was der Strom aus PV und Speicher sonst gekostet hätte. Bezug für die Wärmepumpe wird nach dem Kaskadenprinzip dem WP-Vertrag zugeordnet.</div></div>
  </div>
  <div class="grid" style="margin-top:14px">
    <div class="panel"><div class="ph"><b>Woher kam der Strom?</b></div><div class="pb sankey" id="bSankey"></div></div>
    <div class="panel"><div class="ph"><b>Zähler</b><span class="r">Zählerstand · berechnet</span></div><div class="pb" style="overflow-x:auto"><table class="tbl" id="zTab"></table>
      <div class="note">„Zählerstand“ = Differenz der per MQTT gemeldeten Zählerstände im Zeitraum. „Berechnet“ = aus den Leistungen summiert. Kleine Abweichungen sind normal (Messzeitpunkte, Programmpausen).</div></div></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Letzte Tage</b><span class="r"><span class="seg" id="tgMode"><button data-m="bereich" class="on">Bereiche</button><button data-m="herkunft">Herkunft</button><button data-m="kosten">Kosten</button></span></span></div>
    <div class="legend" id="lgT" style="padding-top:10px"></div>
    <div class="pb" style="padding-top:0"><div class="chartwrap"><canvas id="cvT"></canvas><div class="tip" id="tipT"></div></div></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Arbeitspreise heute und morgen</b><span class="r" id="pInfo"></span></div>
    <div class="legend" id="lgP" style="padding-top:10px"></div>
    <div class="pb" style="padding-top:0"><div class="chartwrap"><canvas id="cvP"></canvas><div class="tip" id="tipP"></div></div></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Monate je Anbieter</b><span class="r"><span class="seg" id="moMode"><button data-m="kwh" class="on">Bezug kWh</button><button data-m="eur">Kosten €</button></span></span></div>
    <div class="legend" id="lgM" style="padding-top:10px"></div>
    <div class="pb" style="padding-top:0"><div class="chartwrap" style="height:240px"><canvas id="cvM"></canvas><div class="tip" id="tipM"></div></div>
      <div style="overflow-x:auto;margin-top:12px"><table class="tbl" id="moTab"></table></div>
      <div class="note">Netzbezug je Vertrag nach dem Kaskadenprinzip, Arbeitspreis = Bezug × Preis im Augenblick des Bezugs (aus den Vertragsangaben errechnet), Grundpreis anteilig nach erfassten Tagen mit dem aktuell eingestellten Grundpreis. Die Rechnung des Anbieters kann leicht abweichen.</div></div>
  </div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Monatlicher Verbrauch je Gruppe</b><span class="r"><span class="seg" id="grMode"><button data-m="kwh" class="on">Verbrauch kWh</button><button data-m="eur">Netzkosten €</button></span></span></div>
    <div class="legend" id="lgG" style="padding-top:10px"></div>
    <div class="pb" style="padding-top:0"><div class="chartwrap" style="height:240px"><canvas id="cvG"></canvas><div class="tip" id="tipG"></div></div>
      <div style="overflow-x:auto;margin-top:12px"><table class="tbl" id="grTab"></table></div>
      <div class="note">Gruppen weist du unter Einstellungen → Messstellen zu (Feld „Gruppe“). Die Zuordnung gilt auch rückwirkend, weil jede Messstelle einzeln erfasst wird. „ohne Gruppe“ enthält alle übrigen Verbraucher, z. B. den restlichen Haushalt. Netzkosten = Arbeitspreis des Netzbezugs (ohne Grundpreis); Eigenversorgung = Anteil aus PV und Speicher.</div></div>
  </div>
  <div class="grid main2" id="grWoher" style="margin-top:14px"></div>
</section>

<!-- ================= Solar ================= -->
<section class="view" id="v-so">
  <iframe class="ebf" id="fSolar" data-src="/solar/?eingebettet=1&amp;teil=anzeige&amp;id=fSolar" title="Solaranlage"></iframe>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Abgleich Reiter Solar ↔ Übersicht</b><span class="r" id="abgQ"></span></div><div class="pb">
    <table class="vbt" id="abgTbl"></table>
    <div class="note">Der Reiter Solar zeigt die Sicht des Wechselrichters: Sein „Netz“ ist der Huawei-Zähler am Haushaltszweig. Strom, der von dort zur Wärmepumpe fließt, zählt er deshalb als <b>Einspeisung</b>, und Eigenverbrauch/Autarkie beziehen sich nur auf den Haushaltszweig. Die Übersicht rechnet für das ganze Haus inkl. Wärmepumpe (Netzanschluss).</div>
  </div></div>
</section>

<!-- ================= Heizung ================= -->
<section class="view" id="v-hz">
  <div class="panel"><div class="ph"><b>Wärmepumpe · alle Daten</b><span class="r">Übersicht · Energie · Werte</span></div>
    <div class="pb" style="padding-top:0"><iframe class="ebf" id="fWp" data-src="/wp/?eingebettet=1&amp;teil=anzeige&amp;id=fWp" title="Wärmepumpe"></iframe></div></div>

  <div class="grid hz2">
    <div class="panel"><div class="ph"><b>Wärmepumpe kurz</b><span class="r">Daten oben</span></div><div class="pb"><dl class="kv" id="wpKv"></dl></div></div>
    <div class="panel"><div class="ph"><b>Elektrische Leistung Wärmepumpe</b></div><div class="pb"><dl class="kv" id="wpEl"></dl><div class="note" id="wpElNote"></div></div></div>
  </div>
  <div class="grid hz2" id="fbh"></div>
</section>

<!-- ================= Diagramme ================= -->
<section class="view" id="v-dg">
  <div class="panel"><div class="ph"><b>Diagramme</b><span class="small" id="dgInfo"></span>
    <span class="r dgtools">
      <span class="rng" id="dgRng"></span>
      <span class="seg" id="dgSp" title="Spalten"></span>
      <select class="sel2" id="dgFilter" title="Gruppe"></select>
      <button class="btn" id="dgNeu">+ Diagramm</button>
      <button class="btn" id="dgUp" title="config.json des MQTT-Dashboard-MK4 hochladen">⇪ Konfiguration hochladen</button>
    </span></div></div>
  <input type="file" id="dgFile" accept=".json,application/json" style="display:none">
  <div id="dgBox"></div>
</section>
<div class="dgmod" id="dgImp"><div class="panel dgdlg" style="max-width:560px"><div class="ph"><b>Konfiguration hochladen</b></div><div class="pb">
  <div id="dgImpTxt" class="small" style="line-height:1.6"></div>
  <div class="acts"><button class="btn pri" data-m="ersetzen">Ersetzen</button><button class="btn" data-m="anhaengen">Anhängen</button><button class="btn" data-m="">Abbrechen</button><span class="msg" id="dgImpMsg"></span></div>
</div></div></div>
<div class="dgmod" id="dgMod"><div class="panel dgdlg"><div class="ph"><b id="dgEdTitel">Diagramm</b><span class="r"><button class="btn" id="dgEdX">✕</button></span></div><div class="pb">
  <div class="form">
    <div class="f span2"><label>Name</label><input type="text" id="de_name" maxlength="80"></div>
    <div class="f"><label>Gruppe</label><select class="sel2" id="de_gruppe"></select></div>
    <div class="f"><label>Standard-Einheit</label><input type="text" id="de_einheit" maxlength="16" placeholder="z. B. °C"></div>
    <div class="f"><label>Höhe</label><select class="sel2" id="de_hoehe"><option value="s">Klein</option><option value="m">Mittel</option><option value="l">Groß</option></select></div>
    <div class="f"><label>Linienart</label><select class="sel2" id="de_stufen"><option value="0">Linie</option><option value="1">Stufen (Schaltzustände)</option></select></div>
    <div class="f"><label>Zeitraum</label><select class="sel2" id="de_zeitraum"></select></div>
    <div class="f"><label class="chk"><input type="checkbox" id="de_fuellen"> Fläche füllen</label></div>
    <div class="f"><label>Y-Min / Y-Max links</label><div style="display:flex;gap:6px"><input type="text" id="de_y_min" placeholder="auto"><input type="text" id="de_y_max" placeholder="auto"></div></div>
    <div class="f"><label>Y-Min / Y-Max rechts</label><div style="display:flex;gap:6px"><input type="text" id="de_y2_min" placeholder="auto"><input type="text" id="de_y2_max" placeholder="auto"></div></div>
  </div>
  <div class="ph" style="padding-left:0;margin-top:10px"><b>Topics</b><span class="r small">bis zu 12 · Achse „auto“: gleiche Einheit wie das erste Topic links, andere rechts</span></div>
  <div style="overflow-x:auto"><table class="vbt" id="deSer"></table></div>
  <datalist id="deTopics"></datalist>
  <div class="acts"><button class="btn" id="deAdd">+ Topic</button></div>
  <div class="acts" style="border-top:1px solid var(--line);padding-top:12px"><button class="btn pri" id="deSave">Speichern</button><button class="btn warn" id="deDel">Diagramm löschen</button><span class="msg" id="deMsg"></span></div>
</div></div></div>

<!-- ================= Einstellungen ================= -->
<section class="view" id="v-set">
  <nav class="snav" id="setNav">
    <button data-s="allg" class="on">Allgemein</button><button data-s="mqtt">MQTT</button><button data-s="mess">Messstellen</button>
    <button data-s="vert">Verträge</button><button data-s="dia">Diagramme</button><button data-s="solar">Solaranlage</button><button data-s="wp">Wärmepumpe</button>
    <button data-s="imp">Import</button><button data-s="log">Protokoll</button>
  </nav>
  <div class="sset" data-s="allg">
  <div class="grid" style="gap:14px">
    <div class="panel"><div class="ph"><b>Webseite und System</b></div><div class="pb">
      <div class="form">
        <div class="f"><label>Port</label><input type="number" id="c_web_port"><div class="h">für alle Seiten (Energie, Solar, Wärmepumpe)</div></div>
        <div class="f"><label>Titel</label><input type="text" id="c_web_titel"></div>
        <div class="f"><label class="chk"><input type="checkbox" id="c_sy_standby_verhindern"> Standby des PCs verhindern (Windows)</label><div class="h">sonst brechen Abfrage und Steuerung ab, wenn der Rechner schläft</div></div>
      </div>
    </div></div>

    <div class="acts" style="margin-top:0"><button class="btn pri sv">Speichern</button><span class="msg msgSave"></span></div>
  </div>
  </div>
  <div class="sset" data-s="mqtt">
  <div class="grid" style="gap:14px">
    <div class="panel"><div class="ph"><b>MQTT-Broker</b><span class="r">gilt für alle Bereiche</span></div><div class="pb">
      <div class="form">
        <div class="f"><label class="chk"><input type="checkbox" id="c_mq_aktiv"> MQTT aktiv</label></div>
        <div class="f"><label>Broker</label><input type="text" id="c_mq_host" placeholder="z. B. 192.168.200.10"></div>
        <div class="f"><label>Port</label><input type="number" id="c_mq_port"></div>
        <div class="f"><label>Benutzer</label><input type="text" id="c_mq_benutzer" autocomplete="off"></div>
        <div class="f"><label>Passwort</label><input type="password" id="c_mq_passwort" autocomplete="new-password"><div class="h" id="pwHint">leer lassen = unverändert</div></div>
        <div class="f"><label>Client-ID</label><input type="text" id="c_mq_client_id"><div class="h">Bereiche hängen -solar bzw. -wp an</div></div>
      </div>
      <div class="note">Über diesen Broker empfängt das Programm die Messstellen (Shelly, Zähler, Heizung) und sendet die Werte aller Bereiche: Solar unter <span class="hl">huawei_solar/…</span>, Wärmepumpe unter <span class="hl">bosch_wp/…</span> (wie bisher, einstellbar in den Bereichen) und die Energie-Werte unter dem Basis-Topic unten.</div>
      <div class="acts"><button class="btn" id="btnTestMq">Broker testen</button><span class="msg" id="msgMq"></span></div>
    </div></div>

    <div class="panel"><div class="ph"><b>Energie-Werte per MQTT</b><span class="r" id="mqZahl"></span></div><div class="pb">
      <div class="form">
        <div class="f"><label class="chk"><input type="checkbox" id="c_em_senden"> Energie-Werte senden</label></div>
        <div class="f"><label>Basis-Topic</label><input type="text" id="c_em_basis_topic"><div class="h">z. B. energie → energie/leistung/pv_w</div></div>
        <div class="f"><label>Sendeintervall (s)</label><input type="number" id="c_em_intervall_s" min="2"></div>
        <div class="f"><label>Senden erzwingen nach (s)</label><input type="number" id="c_em_erzwingen_s" min="0"><div class="h">nur bei „nur Änderungen“</div></div>
        <div class="f"><label class="chk"><input type="checkbox" id="c_em_retain"> Retain setzen</label></div>
        <div class="f"><label class="chk"><input type="checkbox" id="c_em_nur_aenderungen"> Nur Änderungen senden</label></div>
        <div class="f"><label class="chk"><input type="checkbox" id="c_em_json_topic"> Zusätzlich alles als JSON (…/json)</label></div>
      </div>
      <div class="acts"><input class="search" id="mqFilter" placeholder="Topic suchen"><button class="btn" id="mqAlle">alle</button><button class="btn" id="mqKeine">keine</button><span class="msg" id="mqMsg"></span></div>
      <div style="max-height:380px;overflow:auto;margin-top:8px"><table class="tbl" id="mqTab"></table></div>
      <div class="note">Haken = wird gesendet. Änderungen der Auswahl gelten sofort; abgewählte Werte werden beim Broker gelöscht (bei Retain).</div>
    </div></div>

    <div class="acts" style="margin-top:0"><button class="btn pri sv">Speichern</button><span class="msg msgSave"></span></div>
  </div>
  </div>
  <div class="sset" data-s="mess">

  <div class="panel"><div class="ph"><b>Messstellen per MQTT · Grundeinstellungen</b><span class="r" id="msBroker"></span></div><div class="pb">
    <div class="note" style="margin:0 0 12px">Leistung in Watt, <b>+ = Verbrauch bzw. Bezug</b>. Ausnahme „Solaranlage“: + = Erzeugung. Zeigt ein Wert das falsche Vorzeichen, Faktor <b>-1</b> eintragen; kW → Faktor 1000.
      <b>JSON-Feld</b>: leer, wenn die Nachricht nur eine Zahl ist, sonst der Pfad, z. B. <code>apower</code>, <code>total_act_power</code> oder <code>E320.Power</code>.
      Zählerstände in kWh (Wh → Faktor 0,001). Ein Klick in ein Topic-Feld und danach auf ein Topic in der Suche unten übernimmt es.</div>
    <div class="form" style="margin-top:6px">
      <div class="f"><label>Max. Alter der Messwerte (s)</label><input type="number" id="ms_alter" min="5" step="1"><div class="h">ältere Werte gelten als veraltet; Zähler, die nur alle 5 min senden, werden dann durch die Huawei-/Shelly-Werte ersetzt</div></div>
      <div class="f"><label>Netzleistung im Energiefluss</label><select id="ms_netzq" class="sel2"><option value="huawei">Huawei-Zähler + WP-Zweig</option><option value="z1">Zähler am Netzanschluss</option></select><div class="h">Huawei-Zähler + WP-Zweig passt genau zum Reiter Solar: PV, Speicher, Wechselrichter und Haushaltszweig stammen aus demselben Modbus-Abruf. Zähler: amtlicher Zähler, aber anderer Messzeitpunkt als der Wechselrichter → kurzzeitige Abweichungen.</div></div>
      <div class="f"><label>Unterzähler im Schema</label><select id="ms_schema" class="sel2"><option value="0">parallel an der Hausverteilung</option><option value="1">hinter dem Haushalt + Rest</option></select><div class="h">„hinter dem Haushalt“: Haushalt zeigt den ganzen Haushaltszweig, dahinter die Unterzähler und ein virtueller Zähler = Haushalt − Unterzähler</div></div>
      <div class="f"><label>Name virtueller Zähler</label><input type="text" id="ms_rest" maxlength="30" placeholder="Allgemeinstrom"><div class="h">z. B. Allgemeinstrom (Treppenhaus, Keller, Außenlicht …)</div></div>
    </div>
  </div></div>
  <div id="msListe"></div>
  <div class="panel msp" style="--msc:#f87171"><div class="ph"><b><span class="nr">6</span>Fußbodenheizung (Homematic IP)</b><span class="r">über die HmIP-MQTT-Bridge</span></div><div class="pb">
    <div class="form">
      <div class="f"><label class="chk"><input type="checkbox" id="hz_aktiv"> Fußbodenheizung anzeigen</label></div>
      <div class="f"><label>Basis-Topic der Bridge</label><input type="text" id="hz_basis" data-topic="1" placeholder="homematic"><div class="h" id="hzBasisH">nur für die automatische Erkennung (wenn unten keine eigenen Topics eingetragen sind)</div></div>
    </div>
    <div class="ph" style="padding-left:0;margin-top:6px"><b>Eigene Topics je Regler</b><span class="r small">z. B. ein Regler je Wohnung</span></div>
    <table class="vbt" id="hzRegTab"></table>
    <div class="acts" style="margin-top:6px"><button class="btn" id="hzRegAdd">+ Regler</button><span class="small">Topic des Geräts, z. B. <span class="hl">homematic/flur-og/fussbodenheizung-og</span> (mit oder ohne „/json“). Sobald hier ein Topic steht, werden nur diese Regler abonniert und angezeigt; alle Felder leer = automatische Erkennung über das Basis-Topic.</span></div>
    <div class="note"><b>Automatische Erkennung</b> (ohne eigene Topics): Du musst je Aktor nichts eintragen. Die HmIP-MQTT-Bridge sendet jedes Homematic-Gerät unter <span class="hl">&lt;Basis-Topic&gt;/&lt;Raum&gt;/&lt;Gerät&gt;/json</span>. Das Energie-Dashboard hört auf <span class="hl">&lt;Basis-Topic&gt;/#</span> und nimmt automatisch jedes Gerät auf, das Ventilwerte (Ventilöffnung je Kanal) sendet – also die Fußbodenheizungsaktoren. Jeder Aktor wird eine eigene Karte im Reiter Heizung, mit seinen Kanälen (Zonen) darin. Thermostate, Fensterkontakte usw. werden ignoriert. Unten ordnest du jeden Aktor seiner Wohnung zu (je Wohnung ein Regler) – im Reiter Heizung erscheint dann jede Wohnung als eigener Bereich. Außerdem kannst du jedem Aktor und jeder Zone einen Namen geben und Aktoren ausblenden.</div>
    <div id="hzNamen" style="margin-top:12px"></div>
  </div></div>
  <div class="acts"><button class="btn pri" id="msSave">Messstellen speichern</button><span class="msg" id="msMsg"></span></div>
  <div class="panel" style="margin-top:18px"><div class="ph"><b>Topics im Broker suchen</b></div><div class="pb">
    <div class="acts" style="margin-top:0"><input class="search" id="tsFilter" placeholder="Filter, z. B. shelly oder Z1"><button class="btn" id="tsGo">Suchen (6 s)</button><span class="msg" id="tsMsg"></span></div>
    <div class="topics"><table class="tbl" id="tsTab"></table></div>
  </div></div>
  </div>
  <div class="sset" data-s="vert">
  <div class="panel"><div class="ph"><b>Stromverträge</b><span class="r">Namen und Preise</span></div><div class="pb">
    <div class="ctl" id="tForm"></div>
    <div class="form" style="margin-top:14px">
      <div class="f"><label>Einspeisevergütung (ct/kWh)</label><input type="number" step="0.01" min="0" id="t_einsp"><div class="h">für die Einspeisung am Netzanschluss</div></div>
    </div>
    <div class="acts"><button class="btn pri" id="tSave">Verträge speichern</button><span class="msg" id="tMsg"></span></div>
    <div class="note"><b>Preisbestandteile:</b> Häkchen „Preisbestandteile vom Preisblatt eintragen“ setzen und die Werte übernehmen – je Zeitraum wahlweise <b>brutto oder netto</b> (netto wird mit der MwSt des Vertrags hochgerechnet) und als <b>einzelne Bestandteile</b> (Steuern/Umlagen, Netzentgelte und Messentgelte je €/Monat oder €/Jahr, Versorgeranteil) oder <b>nur als Summen</b> (Verbrauchspreis und Grundpreis gesamt, z. B. aus der Preisübersicht). Ändern sich Preise zu einem Stichtag (z. B. ab 1. Januar), einen weiteren Zeitraum mit „gültig ab“ anlegen – bis dahin gilt der vorige. Unter jedem Zeitraum steht die Summe brutto zum Vergleich mit dem Preisblatt. Dynamischer Arbeitspreis = Börsenpreis × (1 + MwSt) + Verbrauchspreis brutto.</div>
    <div class="note">Ohne Bestandteile: Dynamischer Preis = (Börsenpreis + Aufschlag) × (1 + MwSt). Der Börsenpreis (EPEX Day-Ahead, Viertelstunden) kommt aus derselben Quelle wie Smart-Laden; die Gebotszone stellst du im Reiter <a href="#so">Solar</a> → Smart-Laden ein. In den Aufschlag gehören Netzentgelt, Umlagen, Stromsteuer und die Gebühr des Anbieters (netto). Fehlt der Börsenpreis, wird der feste Preis als Ersatz verwendet.</div>
  </div></div>
  </div>
  <div class="sset" data-s="solar">
  <div class="note" style="margin:0 0 10px">Wechselrichter, MQTT-Topics der Solaranlage, Verbraucher-Sensoren für das Lastspitzen-Abfangen und die <b>Freigabe der Steuerung (PIN, Anlage bestätigen)</b>. Smart-Laden und Lastspitzen stellst du im Reiter <a href="#so">Solar</a> ein.</div>
  <iframe class="ebf" id="fSolarSet" data-src="/solar/?eingebettet=1&amp;teil=einstellungen&amp;id=fSolarSet" title="Einstellungen Solaranlage"></iframe>
  </div>
  <div class="sset" data-s="wp">
  <div class="note" style="margin:0 0 10px">Connect-Key K 40 RF (Adresse, Token), Abfrage und MQTT-Topics der Wärmepumpe.</div>
  <iframe class="ebf" id="fWpSet" data-src="/wp/?eingebettet=1&amp;teil=einstellungen&amp;id=fWpSet" title="Einstellungen Wärmepumpe"></iframe>
  </div>
  <div class="sset" data-s="dia">
  <div class="panel"><div class="ph"><b>Eigene Diagramme in Solar und Heizung</b><span class="r">Anzeige unter dem jeweiligen Verlauf</span></div><div class="pb">
    <div class="note">Je Diagramm wählst du den Reiter (Solar oder Heizung), einen Titel und die Standard-Einheit; darin bis zu 6 Linien, jede aus einem MQTT-Topic und auf Wunsch mit eigener Einheit (je Einheit eine eigene Achse, erste links, weitere rechts) (JSON-Feld leer, wenn die Nachricht nur eine Zahl ist; Faktor z. B. 0,001 für W → kW). Aufgezeichnet wird ein Mittelwert pro Minute für die letzten 72 Stunden. Topics findest du mit der Topic-Suche unter <a href="#set/mess">Messstellen</a>.</div>
    <div id="dgListe"></div>
    <div class="acts"><button class="btn" id="dgAdd">+ Diagramm</button><button class="btn pri" id="dgSave">Diagramme speichern</button><span class="msg" id="dgMsg"></span></div>
  </div></div>
  <div class="panel" style="margin-top:14px"><div class="ph"><b>Reiter Diagramme</b><span class="r">Format des MQTT-Dashboard-MK4</span></div><div class="pb">
    <div class="note" style="margin:0 0 14px">Die Diagramme im Reiter <a href="#dg">Diagramme</a> lassen sich aus dem <b>MQTT-Dashboard-MK4</b> übernehmen: dort unter Einstellungen → Konfiguration sichern die Datei herunterladen und hier hochladen (auch v1.x-Dateien). Übernommen werden Diagramme, Gruppen und virtuelle Topics – Schalter, Slider und Anzeigen nicht. Höhen wie im MK4: Klein 160 px, Mittel 240 px, Groß 360 px. Der Export (MK4-Format) lässt sich im MK4 wieder hochladen.</div>
    <div class="form">
      <div class="f"><label>Datei (config.json des MK4)</label><input type="file" id="rdFile" accept=".json,application/json"></div>
      <div class="f"><label>Beim Hochladen</label><select class="sel2" id="rdModus"><option value="ersetzen">bisherige Diagramme ersetzen</option><option value="anhaengen">an bisherige anhängen</option></select></div>
      <div class="f"><label>&nbsp;</label><div style="display:flex;gap:8px"><button class="btn pri" id="rdUp">Hochladen</button><a class="btn" href="api/reiter/export" download style="white-space:nowrap">⇩ Export</a></div></div>
    </div>
    <div class="msg" id="rdMsg" style="margin-top:8px"></div>
    <div class="form" style="margin-top:14px">
      <div class="f"><label>Standard-Zeitraum</label><select class="sel2" id="rd_standard_h"></select></div>
      <div class="f"><label>Spalten (Standard)</label><select class="sel2" id="rd_spalten"><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select><div class="h">im Reiter umschaltbar, je Browser gemerkt</div></div>
    </div>
    <div class="ph" style="padding-left:0;margin-top:12px"><b>Gruppen</b></div>
    <table class="vbt" id="rdGr"></table>
    <div class="acts" style="margin-top:6px"><button class="btn" id="rdGrAdd">+ Gruppe</button></div>
    <div class="ph" style="padding-left:0;margin-top:12px"><b>Virtuelle Topics</b><span class="r small">Formel mit a, b, c … für die Quell-Topics, z. B. <span class="hl">max(0, b - a)</span></span></div>
    <table class="vbt" id="rdVt"></table>
    <div class="acts" style="margin-top:6px"><button class="btn" id="rdVtAdd">+ virtuelles Topic</button><span class="small">Funktionen: abs, min, max, round, pow, sqrt, log, log10, exp, floor, ceil, sin, cos, tan, pi</span></div>
    <div class="acts"><button class="btn pri" id="rdSave">Reiter Diagramme speichern</button><span class="msg" id="rdSaveMsg"></span></div>
  </div></div>
  </div>
  <div class="sset" data-s="imp">
    <div class="panel"><div class="ph"><b>Einstellungen der bisherigen Programme übernehmen</b></div><div class="pb">
      <div class="note" style="margin-top:0">Die <b>config.json</b> neben der bisherigen exe auswählen. Übernommen werden Gateway und Token (Wärmepumpe) bzw. Wechselrichter, PIN, bestätigte Anlage, Smart-Laden, Lastspitzen, Verbraucher-Sensoren und MQTT-Auswahl (Solar). Ist hier noch kein Broker eingetragen, wird auch der Broker übernommen.
        <b>Zur Sicherheit</b> ist die Steuerung danach gesperrt und Smart-Laden/Lastspitzen stehen auf Probebetrieb. Die alten Programme bitte vorher beenden – zwei Programme am selben Wechselrichter stören sich.</div>
      <div class="form">
        <div class="f"><label>Bosch-WP-Dashboard · config.json</label><input type="file" id="impWp" accept=".json,application/json"></div>
        <div class="f"><label>Huawei-Solar-Dashboard · config.json</label><input type="file" id="impSo" accept=".json,application/json"></div>
        <div class="f" id="impPinBox" style="display:none"><label>Aktuelle Solar-PIN</label><input type="password" id="impPin" autocomplete="off"><div class="h">nötig, weil der Import PIN und Anlage ersetzt</div></div>
      </div>
      <div class="acts"><button class="btn" id="impGo">Übernehmen</button><span class="msg" id="impMsg"></span></div>
    </div></div>

  </div>
  <div class="sset" data-s="log">
    <div class="panel"><div class="ph"><b>Protokoll</b><span class="r" id="cfgPath"></span></div><div class="pb"><div class="log" id="log"></div></div></div>
  </div>
</section>
</main>

<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf=(v,d=0)=>v==null||isNaN(v)?'–':Number(v).toLocaleString('de-DE',{minimumFractionDigits:d,maximumFractionDigits:d});
function pw(w,html=true){ if(w==null) return '–'; const a=Math.abs(w); const s=html?'<small>':' ', e=html?'</small>':'';
  return a>=1000? nf(w/1000,a>=10000?1:2)+s+'kW'+e : nf(w)+s+'W'+e; }
function pws(w){ return pw(w,false); }
function kwh(wh,html=true){ if(wh==null) return '–'; const v=wh/1000; return nf(v,v>=100?0:v>=10?1:2)+(html?'<small>kWh</small>':' kWh'); }
function eur(v,html=true){ return v==null?'–':nf(v,2)+(html?'<small>€</small>':' €'); }
function ct(v,d=1,html=true){ return v==null?'–':nf(v,d)+(html?'<small>ct</small>':' ct'); }
function uhr(t){ return new Date(t*1000).toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'}); }
function lsGet(k){try{return localStorage.getItem(k);}catch(e){return null;}}
function lsSet(k,v){try{localStorage.setItem(k,v);}catch(e){}}

const QF={pv:'#f5a524',akku:'#a78bfa',netz_haus:'#60a5fa',netz_wp:'#f472b6',unbekannt:'#5d6b77'};
const QORD=['pv','akku','netz_haus','netz_wp','unbekannt'];
// Farben so gewählt, dass auch gleichartige Verbraucher (1/2) klar verschiedene Farbtöne haben
const SF={haushalt:'#2dd4bf',wohnung1:'#4ade80',wohnung2:'#d9f99d',ladepunkt1:'#38bdf8',ladepunkt2:'#818cf8',klima1:'#e879f9',klima2:'#f5d0fe',
  waschmaschine1:'#fde047',waschmaschine2:'#ca8a04',trockner1:'#f87171',trockner2:'#fecaca',ebike1:'#e2e8f0',ebike2:'#94a3b8',
  wp_innen:'#fb923c',wp_aussen:'#ffd7b0',wp:'#fb923c',akku:'#a78bfa',einspeisung:'#86efac',verluste:'#5d6b77',differenz:'#3b4652'};
const FREI=Array.from({length:12},(_,i)=>'frei'+(i+1));      // frei hinzufügbare Messstellen
const UNTER=['wohnung1','wohnung2','ladepunkt1','ladepunkt2','klima1','klima2','waschmaschine1','waschmaschine2','trockner1','trockner2','ebike1','ebike2',...FREI];
['#06b6d4','#eab308','#ec4899','#84cc16','#8b5cf6','#f43f5e','#14b8a6','#f59e0b','#6366f1','#22c55e','#d946ef','#0ea5e9'].forEach((c,i)=>{ SF['frei'+(i+1)]=c; });
const SORD=['haushalt',...UNTER,'wp_innen','wp_aussen','wp','akku','einspeisung','verluste','differenz'];
const VERBR=s=>!['akku','einspeisung','verluste','differenz'].includes(s);
let D=null, CFG=null, CINFO=null;

function tName(t){ return D&&D.tarife&&D.tarife[t]?D.tarife[t].name:(t==='haus'?'Haushalt':'Wärmepumpe'); }
function hatUnterHaus(){ return !!D && UNTER.some(k=>D.aktiv[k]&&D.zweige[k]!=='wp'); }
function qName(q){ return q==='pv'?'PV':q==='akku'?'Speicher':q==='netz_haus'?'Netz · '+tName('haus'):q==='netz_wp'?'Netz · '+tName('wp'):'nicht zuzuordnen'; }
function hinterHaushalt(){ return !!(D&&D.schema&&D.schema.unter_hinter_haushalt); }
function imRest(){ return !!(D&&D.eltern&&Object.values(D.eltern).includes('haushalt')); }
function sName(s){ if(typeof s==='string'&&s.startsWith('rest:')) return 'Rest'; switch(s){ case 'haushalt': return !hatUnterHaus()&&!imRest()?'Haushalt':(hinterHaushalt()||imRest())?((D.schema&&D.schema.rest_name)||'Allgemeinstrom'):'Haushalt (Rest/Allgemein)';
  case 'wp': return 'Wärmepumpe'; case 'akku': return 'Speicher laden'; case 'einspeisung': return 'Einspeisung';
  case 'verluste': return 'Wandlungsverluste'; case 'differenz': return 'Messabweichung';
  default: return (D&&D.namen&&D.namen[s])||s; } }
function zweig(s){ if(['wp','wp_innen','wp_aussen'].includes(s)) return 'wp'; if(UNTER.includes(s)&&D&&D.zweige[s]==='wp') return 'wp'; return 'haus'; }

// ---------- Tabs ----------
let VIEW='ov', SSEC=lsGet('ed_sset')||'allg';
function hashSetzen(){ history.replaceState(null,'','#'+VIEW+(VIEW==='set'?'/'+SSEC:'')); }
function tabZeigen(v){ document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x.dataset.v===v));
  document.querySelectorAll('.view').forEach(x=>x.classList.toggle('on',x.id==='v-'+v)); VIEW=v; hashSetzen(); onView(); }
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>tabZeigen(t.dataset.v));
function ssetZeigen(k){ if(!document.querySelector('.sset[data-s="'+k+'"]')) k='allg'; SSEC=k; lsSet('ed_sset',k);
  document.querySelectorAll('#setNav button').forEach(x=>x.classList.toggle('on',x.dataset.s===k));
  document.querySelectorAll('.sset').forEach(x=>x.classList.toggle('on',x.dataset.s===k));
  if(VIEW==='set') hashSetzen(); if(k==='log') loadLog(); if(k==='mqtt') loadAuswahl(); if(k==='mess') msLive(); frames(); }
document.querySelectorAll('#setNav button').forEach(b=>b.onclick=()=>ssetZeigen(b.dataset.s));
function fromHash(){ const h=location.hash.slice(1).split('/'); const map={vb:'ko',ms:'set'}; let v=map[h[0]]||h[0];
  if(h[0]==='ms') h[1]='mess';
  if(!document.querySelector('.tab[data-v="'+v+'"]')) return; if(v==='set'&&h[1]) ssetZeigen(h[1]); if(v!==VIEW) tabZeigen(v); }
window.addEventListener('hashchange',fromHash);
function onView(){ if(VIEW==='ov'){ loadVerlauf(); poll(); } if(VIEW==='ko'){ loadBilanz(); loadTage(); loadPreise(); loadKosten(); }
  if(VIEW==='set'){ loadCfg(); ssetZeigen(SSEC); } if(VIEW==='hz') renderHz(); if(VIEW==='dg') loadRd(); frames(); render(); }
// Bereichsseiten (Solar, Wärmepumpe) eingebettet: nur laden, solange sichtbar; Höhe kommt von der Seite selbst
function sichtbar(el){ const v=el.closest('.view'); const st=el.closest('.sset'); return !!v&&v.classList.contains('on')&&(!st||st.classList.contains('on')); }
function frames(){ document.querySelectorAll('.ebf').forEach(f=>{ const soll=sichtbar(f);
    if(soll&&!f.dataset.geladen){ f.dataset.geladen='1'; f.src=f.dataset.src; }
    else if(!soll&&f.dataset.geladen){ delete f.dataset.geladen; f.src='about:blank'; } }); sichtMelden(); }
window.addEventListener('message',e=>{ const d=e.data||{}; if(!d.ed_hoehe) return;
  document.querySelectorAll('.ebf').forEach(f=>{ if(f.contentWindow===e.source) f.style.height=Math.max(200,d.ed_hoehe)+'px'; }); });
function sichtMelden(){ document.querySelectorAll('.ebf').forEach(f=>{ if(!f.dataset.geladen||!f.contentWindow) return; const r=f.getBoundingClientRect();
    try{ f.contentWindow.postMessage({ed_sicht:1,top:Math.max(0,-r.top),h:window.innerHeight},'*'); }catch(e){} }); }
window.addEventListener('scroll',sichtMelden,{passive:true}); window.addEventListener('resize',sichtMelden);

// ---------- Daten ----------
let pollAc=null, pollStart=0;
async function poll(){
  // nie zwei Abfragen gleichzeitig – eine Abfrage, die länger als 6 s hängt (z. B. nach Ruhezustand des
  // Browsers oder abgerissener Verbindung), wird abgebrochen und ersetzt; der Timer allein reicht dafür nicht,
  // weil Browser Timer im Hintergrund anhalten
  if(pollAc){ if(Date.now()-pollStart<6000) return; try{ pollAc.abort(); }catch(e){} }
  const ac=new AbortController(); pollAc=ac; pollStart=Date.now(); const to=setTimeout(()=>ac.abort(),6000);
  try{ const r=await fetch('api/data?t='+Date.now(),{cache:'no-store',signal:ac.signal}); const d=await r.json();
    if(ac!==pollAc) return; const erst=!D; D=d; D._empfangen=Date.now(); render();
    if(erst){ if(BIL) renderBilanz(); if(TAGE) drawTage(); if(MON){ drawMonate(); drawGruppen(); } if(CFG){ msBuild(); tBuild(); } } }
  catch(e){ if(ac===pollAc) showBanner('Keine Verbindung zum Programm … (neuer Versuch läuft)'); }
  finally{ clearTimeout(to); if(ac===pollAc) pollAc=null; }
}
// Zurück im Browser-Tab / App wieder im Vordergrund: sofort neue Daten holen
document.addEventListener('visibilitychange',()=>{ if(!document.hidden) poll(); });
window.addEventListener('pageshow',()=>poll()); window.addEventListener('focus',()=>poll());
function showBanner(t){ const b=$('banner'); b.innerHTML=t||''; b.style.display=t?'block':'none'; }
function dot(id,st,ein){ const e=$(id); e.className='dot '+(st?'ok':ein===false?'off':'err'); }

function render(){
  if(!D) return;
  const S=D.status, F=D.fluss;
  dot('dSo',S.solar.verbunden,S.solar.eingerichtet); dot('dWp',S.wp.verbunden,S.wp.eingerichtet); dot('dMq',S.mqtt.verbunden,S.mqtt.aktiv);
  $('chSo').title='Wechselrichter: '+(S.solar.text||''); $('chWp').title='Gateway: '+(S.wp.text||''); $('chMq').title='Broker: '+(S.mqtt.broker||'')+(S.mqtt.fehler?' – '+S.mqtt.fehler:'');
  const ms=D.messstellen||{}; const okN=Object.values(ms).filter(m=>m.zustand==='ok').length, aktN=Object.values(ms).filter(m=>m.zustand!=='aus').length;
  const alt=F?D.zeit-F.zeit:0;
  $('sub').textContent=`Solar ${S.solar.verbunden?'✓':'–'} · Wärmepumpe ${S.wp.verbunden?'✓':'–'} · Messstellen ${okN}/${aktN}`+(F?' · '+new Date(F.zeit*1000).toLocaleTimeString('de-DE'):'');
  $('sub').classList.toggle('stale',alt>15);
  let ban='';
  if(!S.mqtt.aktiv||!S.mqtt.broker||S.mqtt.broker.startsWith('kein')) ban='MQTT ist aus oder kein Broker eingetragen – die Messstellen (Shelly, Zähler, Heizung) liefern keine Werte. <a href="#set/mqtt">→ Einstellungen → MQTT</a>';
  else if(!S.mqtt.verbunden) ban='MQTT-Broker nicht erreichbar: '+esc(S.mqtt.fehler||S.mqtt.broker);
  if(S.energie_fehler) ban=(ban?ban+'<br>':'')+'Energie-Berechnung: '+esc(S.energie_fehler);
  if(alt>15) ban=(ban?ban+'<br>':'')+'Energiefluss nicht aktuell (Stand vor '+Math.round(alt)+' s)';
  showBanner(ban);
  renderKpis();
  if(VIEW==='ov'){ renderSankey(); renderSchema(); renderBereiche(); renderHerkunft(); }
  if(VIEW==='hz') renderHz();
  if(VIEW==='so') renderAbgleich();
  if(VIEW==='set'&&SSEC==='mess') msLive();
  if(VIEW==='ko') renderKarten();
}

function renderAbgleich(){
  const F=D.fluss; if(!F){ $('abgTbl').innerHTML=''; return; } const w=F.werte;
  const rich=(v,p,m)=>v==null?'–':pws(Math.abs(v))+(Math.abs(v)>20?' '+(v>0?p:m):'');
  const hn=w.huawei_netz, z1=w.netz_z1, ehaus=w.netz!=null?Math.max(0,-w.netz):null;
  const rows=[
    ['PV-Eingang',pws(w.pv),pws(w.pv),'gleicher Wert'],
    ['Speicher',rich(w.akku,'laden','entladen'),rich(w.akku,'laden','entladen'),'gleicher Wert'],
    ['Wechselrichter (AC)',w.wr==null?'–':pws(w.wr),w.wr==null?'–':pws(w.wr),w.solar_shelly!=null?'Shelly Solaranlage misst '+pws(w.solar_shelly):''],
    ['Hausverbrauch',w.haus_huawei==null?'–':pws(w.haus_huawei),pws(w.haus),'Übersicht: Haushaltszweig inkl. Wohnungen/Ladepunkte'],
    ['Netz',hn==null?'–':rich(hn,'Abgabe','Bezug')+' (Huawei-Zähler)',w.netz==null?'–':rich(w.netz,'Bezug','Einspeisung')+(z1!=null&&D.netz_quelle!=='z1'?' · Zähler '+rich(z1,'Bezug','Einspeisung'):''),'Solar: nur Haushaltszweig · Übersicht: ganzes Haus'],
    ['davon zur Wärmepumpe','zählt als Abgabe/Einspeisung',hn!=null&&hn>0?pws(Math.min(hn,w.wp))+' aus dem Haushaltszweig':'–','PV/Speicher-Strom, der die WP versorgt'],
    ['Einspeisung ins Netz',hn==null?'–':pws(Math.max(0,hn)),ehaus==null?'–':pws(ehaus),'Übersicht: nur was wirklich ins Netz geht'],
  ];
  $('abgTbl').innerHTML='<tr><th>Wert</th><th>Reiter Solar</th><th>Übersicht</th><th>Erklärung</th></tr>'+rows.map(r=>`<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td class="small">${esc(r[3])}</td></tr>`).join('');
  $('abgQ').textContent='Netz: '+(F.herkunft.netz||'–');
}
function renderKpis(){
  const F=D.fluss; if(!F){ return; } const w=F.werte, s=F.senken;
  $('kPv').innerHTML=pw(w.pv); $('kPvS').textContent=w.eigenverbrauch_pct!=null?'Eigenverbrauch '+nf(w.eigenverbrauch_pct)+' %':(F.herkunft.solar||'');
  $('kHaus').innerHTML=pw(w.haus); $('kHausS').textContent=hatUnterHaus()?UNTER.filter(k=>D.aktiv[k]&&D.zweige[k]!=='wp'&&s[k]!=null).map(k=>sName(k)+' '+pws(s[k])).join(' · '):'Autarkie '+(w.autarkie_pct==null?'–':nf(w.autarkie_pct)+' %');
  $('kWp').innerHTML=pw(w.waermepumpe!=null?w.waermepumpe:w.wp);
  $('kWpS').textContent=(s.wp_innen!=null||s.wp_aussen!=null)?'innen '+pws(s.wp_innen)+' · außen '+pws(s.wp_aussen):(F.herkunft.wp||'');
  const soc=F.soc; $('kAkku').innerHTML=soc==null?'–':nf(soc)+'<small>%</small>';
  $('kAkkuS').textContent=w.akku>20?'lädt '+pws(w.akku):w.akku<-20?'entlädt '+pws(-w.akku):'Ruhe';
  if(w.netz==null){ $('kNetz').innerHTML='–'; $('kNetzS').textContent='unbekannt'; }
  else { $('kNetz').innerHTML=pw(Math.abs(w.netz)); $('kNetzS').textContent=w.netz>20?'Bezug':w.netz<-20?'Einspeisung':'ausgeglichen'; }
  for(const [i,t] of [[1,'haus'],[2,'wp']]){ const T=D.tarife[t]; $('kT'+i+'L').textContent=T.name;
    $('kT'+i).innerHTML=ct(T.preis,1); const q={boerse:'Börse',fest:'fest',mqtt:'per MQTT',ersatz:'Ersatzpreis!'}[T.quelle]||'';
    const bez=t==='haus'?F.quellen.netz_haus:F.quellen.netz_wp; $('kT'+i+'S').textContent=q+(bez>5?' · bezieht '+pws(bez):''); }
}

// ---------- Sankey ----------
let skMode=lsGet('ed_sk')||'jetzt';
document.querySelectorAll('#skMode button').forEach(b=>{ b.classList.toggle('on',b.dataset.m===skMode); b.onclick=()=>{ skMode=b.dataset.m; lsSet('ed_sk',skMode);
  document.querySelectorAll('#skMode button').forEach(x=>x.classList.toggle('on',x===b)); renderSankey(); }; });
function matrixAusTag(t){ const M={}; if(!t||!t.e) return M; for(const k in t.e){ const [q,s]=k.split('>'); (M[q]=M[q]||{})[s]=t.e[k]; } return M; }
function renderSankey(){
  if(!D) return;
  const M=skMode==='heute'?matrixAusTag(D.heute):(D.fluss?D.fluss.matrix:{}), fmt=skMode==='heute'?(v=>kwh(v,false)):pws;
  sankey($('sankey'),M,fmt); solarAnteil(M,fmt);
  const F=D.fluss; $('skStand').textContent=F?(skMode==='heute'?'heute bis ':'Stand ')+new Date(F.zeit*1000).toLocaleTimeString('de-DE'):'';
  $('skLeg').innerHTML=QORD.filter(q=>q!=='unbekannt').map(q=>`<span><i style="background:${QF[q]}"></i>${esc(qName(q))}</span>`).join('');
}
// Anteil der eigentlichen Solaranlage (PV-Module) am Energiefluss
const NICHT_VERBRAUCH=new Set(['akku','einspeisung','verluste','differenz']);
function solarAnteil(M,fmt){
  const el=$('skSolar'); let tot=0, verbr=0; const ausQ={}, inVerbr={};
  for(const q in M) for(const z in M[q]){ const v=M[q][z]; if(!(v>0)) continue; tot+=v; ausQ[q]=(ausQ[q]||0)+v;
    if(!NICHT_VERBRAUCH.has(z)){ verbr+=v; inVerbr[q]=(inVerbr[q]||0)+v; } }
  const pv=ausQ.pv||0, P=M.pv||{};
  if(tot<=0){ el.innerHTML=''; return; }
  const pz=x=>nf(100*x)+' %';
  const wohin=[['Verbraucher',pv-(P.akku||0)-(P.einspeisung||0)-(P.verluste||0)-(P.differenz||0)],['Speicher',P.akku||0],['Einspeisung',P.einspeisung||0],['Verluste',P.verluste||0]]
    .filter(([,v])=>v>0.5).map(([n,v])=>n+' '+pz(v/pv)).join(' · ');
  const solar=(inVerbr.pv||0)+(inVerbr.akku||0);
  el.innerHTML=`<div class="it"><div class="k">Solaranlage (PV) gibt ab</div><div class="v">${esc(fmt(pv))}</div><div class="d">${pz(pv/tot)} des gesamten Energieflusses</div></div>
    <div class="it"><div class="k">PV-Strom geht an</div><div class="v" style="font-size:14px;margin-top:6px">${pv>0?esc(wohin):'– (keine Erzeugung)'}</div></div>
    <div class="it"><div class="k">Verbrauch gedeckt aus PV</div><div class="v">${verbr>0?pz((inVerbr.pv||0)/verbr):'–'}</div><div class="d">${verbr>0?'mit Speicher '+pz(solar/verbr)+' · Netz '+pz(((inVerbr.netz_haus||0)+(inVerbr.netz_wp||0))/verbr):''}</div></div>`;
}
function sankey(el,M,fmt){
  const qv={}, sv={}; let tot=0;
  for(const q in M) for(const s in M[q]){ const v=M[q][s]; if(!(v>0)) continue; qv[q]=(qv[q]||0)+v; sv[s]=(sv[s]||0)+v; tot+=v; }
  if(tot<=0){ el.innerHTML='<div class="empty">Kein Energiefluss erfasst.</div>'; return; }
  const qs=QORD.filter(q=>qv[q]>tot*0.003), ss=SORD.filter(s=>sv[s]>tot*0.003);
  const W=1000, nw=14, gap=12, x1=190, x2=W-230, n=Math.max(qs.length,ss.length), MIN=30;
  const k=Math.max(120, 300-n*12)/tot;
  function col(keys,vals){ let y=12; const o={}; for(const x of keys){ const h=Math.max(3,vals[x]*k); o[x]={y:y+Math.max(0,(MIN-h)/2),h,off:0}; y+=Math.max(h,MIN)+gap; } o._end=y; return o; }
  const QY=col(qs,qv), SY=col(ss,sv); const H=Math.max(QY._end,SY._end)+6; const xm=(x1+nw+x2)/2;
  const dy=(H-QY._end)/2; for(const q of qs) QY[q].y+=dy;
  let g='';
  for(const q of qs) for(const s of ss){ const v=(M[q]||{})[s]; if(!(v>0)) continue; const h=v*k*(QY[q].h/(qv[q]*k)); const h2=v*k*(SY[s].h/(sv[s]*k));
    const a=QY[q].y+QY[q].off, b=SY[s].y+SY[s].off; QY[q].off+=h; SY[s].off+=h2;
    g+=`<path class="sk-b" d="M${x1+nw},${a} C${xm},${a} ${xm},${b} ${x2},${b} L${x2},${b+h2} C${xm},${b+h2} ${xm},${a+h} ${x1+nw},${a+h} Z" fill="${QF[q]}" opacity=".42"><title>${esc(qName(q))} → ${esc(sName(s))}: ${esc(fmt(v))}</title></path>`; }
  for(const q of qs){ const o=QY[q]; g+=`<rect x="${x1}" y="${o.y}" width="${nw}" height="${o.h}" fill="${QF[q]}"/>`;
    const cy=o.y+o.h/2; g+=`<text class="sk-l" x="${x1-10}" y="${cy-2}" text-anchor="end">${esc(qName(q))}</text><text class="sk-v" x="${x1-10}" y="${cy+12}" text-anchor="end">${esc(fmt(qv[q]))} · ${nf(100*qv[q]/tot)} %</text>`; }
  for(const s of ss){ const o=SY[s]; g+=`<rect x="${x2}" y="${o.y}" width="${nw}" height="${o.h}" fill="${SF[s]||'#8796a3'}"/>`;
    const cy=o.y+o.h/2; g+=`<text class="sk-l" x="${x2+nw+10}" y="${cy-2}">${esc(sName(s))}</text><text class="sk-v" x="${x2+nw+10}" y="${cy+12}">${esc(fmt(sv[s]))}</text>`; }
  const vb=`0 0 ${W} ${H}`, alt=el.firstElementChild;
  if(alt&&alt.tagName.toLowerCase()==='svg'){ if(alt.getAttribute('viewBox')!==vb) alt.setAttribute('viewBox',vb); svgAbgleich(alt,g); }
  else el.innerHTML=`<svg viewBox="${vb}">${g}</svg>`;
}

// ---------- Anlagenschema ----------
// Ein-/Aus-Zustand mit Hysterese: Shelly & Co. senden nur alle paar Sekunden, berechnete Restwerte springen
// dadurch kurz um null – ohne Hysterese würden Leitungen und Kreise ständig an- und ausgehen (Flackern)
const AKTIV={};
// an ab 3 W (auch kleine Verbraucher wie ein 16-W-Gerät werden animiert); aus erst, wenn der Wert 15 s lang
// unter 2 W bleibt – kurze Sprünge auf null (Shelly nur alle 5 s, berechnete Restwerte) lassen nichts flackern
const AN_W=3, AUS_W=2, AUS_NACH_MS=15000;
function aktiv(key,w){ const a=Math.abs(w||0), jetzt=Date.now(); const st=AKTIV[key]||(AKTIV[key]={on:false,unter:0});
  if(a>=AN_W){ st.on=true; st.unter=0; }
  else if(st.on&&a<AUS_W){ if(!st.unter) st.unter=jetzt; else if(jetzt-st.unter>=AUS_NACH_MS) st.on=false; }
  else if(st.on) st.unter=0;
  return st.on; }
// Neues SVG nicht einfach einsetzen, sondern nur geänderte Attribute/Texte übernehmen: Elemente bleiben bestehen,
// Animationen laufen ohne Neustart weiter, nichts blitzt beim Neuzeichnen
function svgAbgleich(ziel,html){
  const neu=document.createElementNS('http://www.w3.org/2000/svg','svg'); neu.innerHTML=html;
  const abgleich=(a,b)=>{
    if(a.childNodes.length!==b.childNodes.length){ while(a.firstChild) a.removeChild(a.firstChild); while(b.firstChild) a.appendChild(b.firstChild); return; }
    for(let i=0;i<a.childNodes.length;i++){ const x=a.childNodes[i], y=b.childNodes[i];
      if(x.nodeType!==y.nodeType||(x.nodeType===1&&x.tagName!==y.tagName)){ a.replaceChild(y.cloneNode(true),x); continue; }
      if(x.nodeType!==1){ if(x.nodeValue!==y.nodeValue) x.nodeValue=y.nodeValue; continue; }
      for(const at of [...x.attributes]) if(!y.hasAttribute(at.name)) x.removeAttribute(at.name);
      for(const at of [...y.attributes]) if(x.getAttribute(at.name)!==at.value) x.setAttribute(at.name,at.value);
      abgleich(x,y); } };
  abgleich(ziel,neu); }
function node(x,y,r,lab,val,col,on){ return `<g class="node${on?' act':''}"><circle cx="${x}" cy="${y}" r="${r}" style="${on?'stroke:'+col:''}"/><text class="nl" x="${x}" y="${y-6}">${esc(lab)}</text><text class="nv" x="${x}" y="${y+12}">${esc(val)}</text></g>`; }
function meter(x,y,lab,sub){ return `<g class="meter"><rect x="${x-30}" y="${y-15}" width="60" height="30"/><text x="${x}" y="${y-1}">${esc(lab)}</text><text x="${x}" y="${y+10}" style="font-size:8.5px">${esc(sub||'')}</text></g>`; }
function flow(d,col,w,rev){ const on=aktiv(d,w); return `<path class="ln" d="${d}"/><path class="fl${on?' on':''}${rev?' rev':''}" d="${d}" style="stroke:${col}"/>`; }
function zNode(x,y,zid,lab,ersatz,col,rolle){
  // Zähler als Knoten: Messwert des Zählers, sonst berechneter Wert (≈)
  let v=null, txt='–', unter='';
  const m=zid&&D.messstellen?D.messstellen[zid]:null; const w=m&&m.werte?m.werte[zid]:null;
  if(w&&w.v!=null&&w.frisch){ v=w.v; txt=pws(Math.abs(v)); unter=v>20?'Bezug':v<-20?'Einspeisung':''; }
  else if(ersatz!=null){ v=ersatz; txt='≈'+pws(Math.abs(ersatz)); unter='berechnet'; }
  const on=aktiv('z'+lab,v);
  return `<g class="node${on?' act':''}"><circle cx="${x}" cy="${y}" r="32" style="${on?'stroke:'+col:''}"/><text class="nl" x="${x}" y="${y-8}">${esc(lab)}</text><text class="nv" x="${x}" y="${y+9}" style="font-size:11.5px">${esc(txt)}</text></g>`+
    `<text class="sk-v" x="${x}" y="${y+50}" text-anchor="middle" style="font-size:10px">${esc(rolle)}</text>`+`<text class="sk-v" x="${x}" y="${y+63}" text-anchor="middle" style="font-size:10px">${esc(unter)}</text>`; }
function kNode(x,y,k,wert,col,unten,virt){ const on=aktiv('k'+k,wert);   // Verbraucher mit Beschriftung rechts (bzw. darunter, wenn rechts Geräte hängen); virt = berechneter Zähler
  return `<g class="node${on?' act':''}${virt?' virt':''}">${virt?'<title>virtueller Zähler: Haushalt − Unterzähler</title>':''}<circle cx="${x}" cy="${y}" r="28" style="${on?'stroke:'+col:''}"/><text class="nv" x="${x}" y="${y+5}" style="font-size:11.5px">${esc(pws(wert))}</text></g>`+
    (unten?`<text class="sk-l" x="${x+36}" y="${y-10}" style="font-size:11.5px">${esc(sName(k))}</text>`:`<text class="sk-l" x="${x+38}" y="${y+(virt?1:5)}">${esc(sName(k))}</text>`+(virt?`<text class="sk-v" x="${x+38}" y="${y+15}" style="font-size:10px">${esc(virt===true?'virtuell = Haushalt − Unterzähler':virt)}</text>`:'')); }
function renderSchema(){
  const F=D.fluss; const svg=$('schema'); if(!F){ svg.innerHTML=''; return; }
  const w=F.werte, s=F.senken, R=D.rollen||{};
  const netz=w.netz||0, zweigWp=w.wp||0, wpSelbst=w.waermepumpe!=null?w.waermepumpe:zweigWp, hz=(w.netz==null?null:netz-zweigWp), wr=w.wr, ak=w.akku||0;
  const zWp=R.z2==='wp'?'Z2':R.z1==='wp'?'Z1':'WP-Z.', zN=R.z1==='netz'?'Z1':R.z2==='netz'?'Z2':'ZÄHLER';
  const wpKinder=['wp_innen','wp_aussen'].filter(k=>s[k]!=null);
  // Geräte, die in einer Wohnung hängen (Unterzähler hinter dem Wohnungszähler), stehen rechts neben ihrer Wohnung
  const kidsOf=p=>UNTER.filter(k=>D.aktiv[k]&&D.eltern&&D.eltern[k]===p);
  const oben=k=>!(D.eltern&&D.eltern[k]);
  const gesamt=k=>(s[k]||0)+kidsOf(k).reduce((a,c)=>a+(s[c]||0),0);   // Wohnung: gemessener Gesamtwert
  // Hinter jedem Unterzähler mit Messstellen: die Messstellen + ein virtueller Rest (Zweig − Messstellen),
  // versetzt in zwei Spalten im halben Zeilenabstand angeordnet (spart Höhe)
  const kinder=k=>{ const kk=kidsOf(k); return kk.length?[...kk,'rest:'+k]:[]; };
  const wertK=c=>c.startsWith('rest:')?(s[c.slice(5)]||0):s[c];
  const farbeK=c=>c.startsWith('rest:')?'#8796a3':SF[c];
  const XS=180, HALB=33;   // halber Zeilenabstand (Zeile = 66)
  const kPos=(xk,y,j)=>[xk+(j%2)*XS, y+j*HALB];
  const zeilen=k=>{ const n=kinder(k).length; return n?Math.floor((n-1)/2)+1:1; };
  const wpPar=UNTER.filter(k=>D.aktiv[k]&&D.zweige[k]==='wp'&&oben(k));  // parallel zur WP am WP-Zähler
  const unterHaus=UNTER.filter(k=>D.aktiv[k]&&D.zweige[k]!=='wp'&&oben(k));
  // Variante „hinter dem Haushalt“: Haushalt = ganzer Haushaltszweig, dahinter Unterzähler + virtueller Rest-Zähler
  const hinter=hinterHaushalt()&&unterHaus.length>0;
  const cons=hinter?[...unterHaus,'haushalt']:['haushalt',...unterHaus];
  const ZEILE=66;
  const stapeln=(liste,y0)=>{ const y=[]; let c=y0; liste.forEach(k=>{ y.push(c); c+=zeilen(k)*ZEILE; }); return y; };
  // ---- WP-Zweig: Verteilpunkt hinter dem WP-Zähler, Wärmepumpe und parallele Verbraucher untereinander
  const yWp=150, xV=560, xWp=660, xKind=845;   // oben Platz für die beiden Stromanbieter
  const kindY=wpKinder.map((k,i)=>wpKinder.length===1?yWp:yWp-ZEILE/2+i*ZEILE);
  const parY=stapeln(wpPar,Math.max(yWp+ZEILE+24,(kindY.length?kindY[kindY.length-1]:yWp)+ZEILE));   // +24: Platz für die Beschriftung „Wärmepumpe“
  const wpUnten=Math.max(yWp, ...kindY, ...wpPar.map((k,i)=>parY[i]+Math.max((zeilen(k)-1)*ZEILE,(kinder(k).length-1)*HALB)));
  // ---- Haushaltszweig beginnt unterhalb des WP-Zweigs
  const yH=Math.max(355, wpUnten+105), yHz=yH-100;
  const consY=stapeln(cons,yH);
  const xC=hinter?720:660, xK=hinter?920:xKind, xHh=545;      // Spalten Verbraucher / Geräte / Haushalt
  // Unterkante: tiefster Kreis (auch versetzte Messstellen und virtueller Rest) + Radius + Beschriftung
  const tiefst=Math.max(...cons.map((k,i)=>consY[i]+Math.max(0,kinder(k).length-1)*HALB));
  const H=Math.max(yH+146, tiefst+58);
  const mitGeraeten=[...cons,...wpPar].some(k=>kidsOf(k).length);
  svg.setAttribute('viewBox','0 0 '+(mitGeraeten?(hinter?920:845)+XS+180:1000)+' '+H);
  let g='';
  g+=flow('M104,'+yWp+' H310', '#60a5fa', netz, netz<0);
  g+=flow('M310,'+yWp+' H'+xV, '#f472b6', zweigWp, false);
  g+=flow('M'+xV+','+yWp+' H'+(xWp-32), '#fb923c', wpSelbst, false);
  wpKinder.forEach((k,i)=>{ const y=kindY[i]; g+=flow(`M${xWp+32},${yWp} C${xWp+90},${yWp} ${xKind-90},${y} ${xKind-28},${y}`, SF[k], s[k], false); });
  wpPar.forEach((k,i)=>{ const y=parY[i]; g+=flow(`M${xV},${yWp} V${y-16} Q${xV},${y} ${xV+16},${y} H${xWp-28}`, SF[k], gesamt(k), false); });
  // Leitungen zu den Messstellen über eine senkrechte Sammelschiene; die der rechten Spalte laufen zwischen den Kreisen der linken
  // abgerundete Ecken (Radius 14) statt rechter Winkel
  // Sammelschiene in der Farbe des Unterzählers (Gesamtwert), davon je Messstelle ein eigener Abzweig –
  // keine gemeinsam genutzten Teilstücke, jede Animation bleibt sichtbar
  const kinderFluss=(x,y,k,xk=xKind)=>{ const kk=kinder(k); if(!kk.length) return; const bx=xk-62, r=14;
    const tief=kPos(xk,y,kk.length-1)[1];
    g+=flow(`M${x+28},${y} H${bx-r} Q${bx},${y} ${bx},${y+r} V${tief-r}`, SF[k]||'#8796a3', gesamt(k), false);
    kk.forEach((c,j)=>{ const [kx,ky]=kPos(xk,y,j);
      g+=flow(j===0?`M${bx-r},${y} H${kx-28}`:`M${bx},${ky-r} Q${bx},${ky} ${bx+r},${ky} H${kx-28}`, farbeK(c), wertK(c), false); }); };
  wpPar.forEach((k,i)=>kinderFluss(xWp,parY[i],k));
  g+=flow('M310,'+yWp+' V'+yH, '#2dd4bf', hz, hz!=null&&hz<0);
  g+=flow('M216,'+yH+' H310', '#f5a524', wr, wr!=null&&wr<0);
  g+=flow(`M96,${yH-68} L162,${yH-22}`, '#f5a524', w.pv, false);
  g+=flow(`M162,${yH+22} L96,${yH+68}`, '#a78bfa', ak, ak<0);
  if(hinter){
    g+=flow(`M310,${yH} H${xHh-34}`, SF.haushalt, w.haus, false);
    cons.forEach((k,i)=>{ const y=consY[i]; g+=flow(i===0?`M${xHh+34},${yH} H${xC-28}`:`M${xHh+34},${yH} C${xHh+90},${yH} ${xC-90},${y} ${xC-28},${y}`, SF[k], gesamt(k), false); kinderFluss(xC,y,k,xK); });
  } else cons.forEach((k,i)=>{ const y=consY[i]; g+=flow(i===0?`M310,${yH} H632`:`M310,${yH} C420,${yH} 470,${y} 632,${y}`, SF[k], gesamt(k), false); kinderFluss(660,y,k); });
  // Knoten
  // Stromanbieter: wie viel gerade über welchen Vertrag aus dem Netz kommt (Kaskade Messkonzept 8)
  const Q=F.quellen||{};
  [['haus',78,'#60a5fa',Q.netz_haus||0],['wp',250,'#f472b6',Q.netz_wp||0]].forEach(([t,x,c,bez])=>{
    const T=(D.tarife||{})[t]||{}, on=aktiv('a'+t,bez), nm=tName(t), kurz=nm.length>19?nm.slice(0,18)+'…':nm;
    g+=flow(t==='haus'?`M${x},74 L70,${yWp-34}`:`M${x},74 C${x},${yWp-60} 120,${yWp-70} 96,${yWp-24}`, c, bez, false);
    g+=`<g class="anb${on?' act':''}"><title>${esc(nm)} – Vertrag ${t==='haus'?'Haushalt':'Wärmepumpe'}</title>`+
       `<rect x="${x-74}" y="16" width="148" height="58" rx="4" style="${on?'stroke:'+c:''}"/>`+
       `<text class="ak" x="${x-64}" y="32">${t==='haus'?'VERTRAG HAUSHALT':'VERTRAG WÄRMEPUMPE'}</text>`+
       `<text class="an" x="${x-64}" y="48">${esc(kurz)}</text>`+
       `<text class="av" x="${x-64}" y="65" style="fill:${on?c:''}">${on?esc(pws(bez)):'0 W'}</text>`+
       `<text class="ap" x="${x+64}" y="65" text-anchor="end">${T.preis==null?'':esc(nf(T.preis,1))+' ct'}</text></g>`; });
  g+=node(70,yWp,34,'NETZ',w.netz==null?'–':pws(Math.abs(netz)),'#60a5fa',aktiv('nNetz',netz));
  g+=zNode(190,yWp,R.z1==='netz'?'z1':R.z2==='netz'?'z2':null,zN,w.netz,'#60a5fa','Netzanschluss');
  g+=`<circle class="jn" cx="310" cy="${yWp}" r="6"/>`;
  g+=zNode(450,yWp,R.z2==='wp'?'z2':R.z1==='wp'?'z1':null,zWp,zweigWp,'#f472b6','WP-Zähler');
  g+=`<circle class="jn" cx="${xV}" cy="${yWp}" r="6"/>`;
  g+=node(xWp,yWp,32,'WP',pws(wpSelbst),'#fb923c',aktiv('nWp',wpSelbst))+`<text class="sk-l" x="${xWp}" y="${yWp+50}" text-anchor="middle">Wärmepumpe</text>`;
  wpKinder.forEach((k,i)=>{ g+=kNode(xKind,kindY[i],k,s[k],SF[k]); });
  const mitKindern=(x,y,k,xk=xKind)=>{ const kk=kidsOf(k); if(!kk.length){ g+=kNode(x,y,k,s[k],SF[k],false,hinter&&k==='haushalt'); return; }
    g+=kNode(x,y,k,gesamt(k),SF[k],true,k==='haushalt');
    kinder(k).forEach((c,j)=>{ const [kx,ky]=kPos(xk,y,j); g+=c.startsWith('rest:')?kNode(kx,ky,c,wertK(c),farbeK(c),false,'virtuell'):kNode(kx,ky,c,s[c],SF[c]); }); };
  wpPar.forEach((k,i)=>mitKindern(xWp,parY[i],k));
  g+=`<g class="meter"><rect x="250" y="${yHz-15}" width="120" height="30"/><text x="310" y="${yHz-1}">HUAWEI</text><text x="310" y="${yHz+10}" style="font-size:8.5px">Zähler Haushalt</text></g>`;
  g+=`<circle class="jn" cx="310" cy="${yH}" r="6"/><text class="sk-v" x="322" y="${yH-12}">Hausverteilung</text>`;
  g+=node(186,yH,30,'WR',wr==null?'–':pws(wr),'#f5a524',aktiv('nWr',wr));
  g+=node(70,yH-90,32,'PV',pws(w.pv),'#f5a524',aktiv('nPv',w.pv));
  g+=node(70,yH+90,32,'SPEICHER',F.soc==null?pws(ak):nf(F.soc)+' %','#a78bfa',aktiv('nAk',ak));
  g+=`<text class="sk-v" x="70" y="${yH+138}" text-anchor="middle">${AKTIV.nAk&&AKTIV.nAk.on?(ak>0?'lädt ':'entlädt ')+esc(pws(Math.abs(ak))):''}</text>`;   // immer vorhanden: gleiche Struktur, kein Neuaufbau
  if(hinter) g+=node(xHh,yH,34,'HAUSHALT',pws(w.haus),SF.haushalt,aktiv('nHh',w.haus))+`<text class="sk-v" x="${xHh}" y="${yH+52}" text-anchor="middle">ganzer Zweig</text>`;
  cons.forEach((k,i)=>mitKindern(xC,consY[i],k,xK));
  // Die Linien werden bei jeder Abfrage neu gezeichnet; damit die Animation dabei nicht neu startet,
  // läuft sie für alle Linien auf einer gemeinsamen Zeitachse weiter (negative Verzögerung = aktuelle Phase)
  svg.style.setProperty('--ph',-(performance.now()%1440).toFixed(0)+'ms');
  // alle grauen Grundlinien zuerst, darüber alle animierten Linien: Leitungen, die sich ein Stück teilen
  // (Sammelschiene), verdecken sonst die Animation der zuvor gezeichneten
  const grund=[]; g=g.replace(/<path class="ln"[^>]*\/>/g,m=>{ grund.push(m); return ''; });
  svgAbgleich(svg,grund.join('')+g);
  $('schemaInfo').textContent='Netz: '+(F.herkunft.netz||'–');
}

// ---------- Bereiche ----------
function mixBar(parts,tot){ if(!(tot>0)) return '<div class="mix"></div>'; return '<div class="mix">'+QORD.filter(q=>parts[q]>0).map(q=>`<i style="width:${100*parts[q]/tot}%;background:${QF[q]}" title="${esc(qName(q))}: ${nf(100*parts[q]/tot)} %"></i>`).join('')+'</div>'; }
function pct(v,t){ return t>0&&v>0?nf(100*v/t)+' %':'–'; }
function renderBereiche(){
  const F=D.fluss; if(!F){ $('bereiche').innerHTML=''; return; }
  const M=F.matrix, S=F.senken; const rows=[];
  for(const s of SORD){ if(S[s]==null) continue; if(['verluste','differenz'].includes(s)&&!(S[s]>5)) continue; if(s==='wp'&&S[s]<=0&&(S.wp_innen!=null)) continue;
    const parts={}; let tot=0; for(const q of QORD){ const v=(M[q]||{})[s]||0; parts[q]=v; tot+=v; }
    const tarif=VERBR(s)?tName(zweig(s)):s==='akku'?tName('haus'):'';
    const imW=D.eltern&&D.eltern[s]?' · in '+sName(D.eltern[s]):'', hatK=UNTER.some(k=>D.eltern&&D.eltern[k]===s&&S[k]!=null)?' (ohne erfasste Geräte)':'';
    rows.push(`<tr><td class="l"><span class="sw2" style="background:${SF[s]}"></span>${esc(sName(s)+hatK)}<span class="small">${esc(imW)}</span></td><td>${pw(S[s])}</td><td>${mixBar(parts,tot)}</td><td>${pct(parts.pv,tot)}</td><td>${pct(parts.akku,tot)}</td><td>${pct((parts.netz_haus||0)+(parts.netz_wp||0),tot)}</td><td class="t">${esc(tarif)}</td></tr>`); }
  $('bereiche').innerHTML='<tr><th>Bereich</th><th>Leistung</th><th>Herkunft</th><th>PV</th><th>Speicher</th><th>Netz</th><th>Vertrag</th></tr>'+rows.join('');
  $('bereichInfo').textContent=F.werte.autarkie_pct!=null?'Autarkie jetzt '+nf(F.werte.autarkie_pct)+' %':'';
}
function renderHerkunft(){
  const F=D.fluss; if(!F) return; const h=F.herkunft;
  const rows=[['Solaranlage',h.solar],['Wärmepumpe',h.wp],['Netz',h.netz],['Haushalt',h.haushalt]];
  if(F.werte.verluste>5) rows.push(['Wandlungsverluste',pws(F.werte.verluste)]);
  if(F.werte.abweichung>5) rows.push(['Messabweichung',pws(F.werte.abweichung)]);
  $('herkunft').innerHTML=rows.map(r=>`<dt>${esc(r[0])}</dt><dd style="white-space:normal">${esc(r[1]||'–')}</dd>`).join('');
  $('hinweise').innerHTML=(F.hinweise||[]).map(esc).join('<br>');
  const A=D.automatik; const nm={aus:'aus',probe:'Probebetrieb',scharf:'SCHARF'};
  if(A){ $('auto').innerHTML=`<dt>Steuerung</dt><dd>${A.steuerung_frei?'<span class="badge warn">freigegeben</span>':'<span class="badge ok">gesperrt</span>'}</dd>
    <dt>Smart-Laden</dt><dd>${nm[A.smart]}${A.laedt?' · lädt':''}</dd><dt>Schnellaktion</dt><dd>${A.schnell?'läuft':'–'}</dd>
    <dt>Lastspitzen</dt><dd>${nm[A.lastspitze]}${A.entlaedt?' · entlädt':''}</dd>`;
    const t=D.tarife.haus; $('autoNote').textContent=t.laedt_speicher?`Der Vertrag „${t.name}“ lädt den Speicher laut Einstellung selbst (Anbieter-Steuerung). Netzladung wird diesem Vertrag zugerechnet.`+(A.smart==='scharf'?' Achtung: Smart-Laden ist zusätzlich scharf – zwei Steuerungen!':''):''; }
}

// ---------- Diagramme ----------
function canvasCtx(cv){ const w=cv.parentElement; const dpr=window.devicePixelRatio||1, W=w.clientWidth, H=w.clientHeight;
  cv.width=W*dpr; cv.height=H*dpr; const c=cv.getContext('2d'); c.setTransform(dpr,0,0,dpr,0,0); return [c,W,H]; }
function niceStep(r){ if(r<=0) return 1; const e=Math.pow(10,Math.floor(Math.log10(r))); for(const m of [1,2,2.5,5,10]) if(r<=m*e) return m*e; return 10*e; }
function lineChart(cv,tip,o){
  // o: {xs:[t], series:[{n,c,v:[],r:bool,dash,step,fill}], fmtL, fmtR, rMin, rMax, now}
  const [c,W,H]=canvasCtx(cv); const hatR=o.series.some(s=>s.r&&!s.aus), hatP=o.series.some(s=>s.p&&!s.aus);
  const L=62,R=12+(hatR?40:0)+(hatP?52:0),T=10,B=24; c.clearRect(0,0,W,H);
  const xs=o.xs; if(!xs.length){ c.fillStyle='#5d6b77'; c.font='12px ui-monospace,monospace'; c.fillText('noch keine Daten',L+10,T+20); cv._geo=null; return; }
  const x0=o.x0!=null?o.x0:xs[0], x1=o.x1!=null?o.x1:xs[xs.length-1]; const X=t=>L+(W-L-R)*(t-x0)/Math.max(1,x1-x0);
  let lo=0,hi=0; for(const s of o.series) if(!s.r&&!s.p&&!s.aus) for(const v of s.v) if(v!=null){ lo=Math.min(lo,v); hi=Math.max(hi,v); }
  let pLo=1e9,pHi=-1e9; for(const s of o.series) if(s.p&&!s.aus) for(const v of s.v) if(v!=null){ pLo=Math.min(pLo,v); pHi=Math.max(pHi,v); }
  if(pLo>pHi){ pLo=0; pHi=1; } if(pHi-pLo<2){ pHi+=1; pLo-=1; } { const ps=niceStep((pHi-pLo)/4); pLo=Math.floor(pLo/ps)*ps; pHi=Math.ceil(pHi/ps)*ps; }
  if(hi-lo<1){ hi=lo+1; } const st=niceStep((hi-lo)/5); lo=Math.floor(lo/st)*st; hi=Math.ceil(hi/st)*st;
  const Y=v=>T+(H-T-B)*(1-(v-lo)/(hi-lo)); const rMin=o.rMin!=null?o.rMin:0, rMax=o.rMax!=null?o.rMax:100; const YR=v=>T+(H-T-B)*(1-(v-rMin)/(rMax-rMin));
  c.strokeStyle='#26313b'; c.lineWidth=1; c.fillStyle='#5d6b77'; c.font='10.5px ui-monospace,monospace'; c.textAlign='right';
  for(let v=lo; v<=hi+1e-9; v+=st){ const y=Y(v); c.beginPath(); c.moveTo(L,y); c.lineTo(W-R,y); c.stroke(); c.fillText(o.fmtL(v),L-6,y+3); }
  const YP=v=>T+(H-T-B)*(1-(v-pLo)/(pHi-pLo));
  c.textAlign='left'; if(hatR){ for(let i=0;i<=4;i++){ const v=rMin+(rMax-rMin)*i/4; c.fillText(o.fmtR(v),W-R+6,YR(v)+3); } }
  if(hatP){ const xp=W-R+6+(hatR?40:0); const pc=(o.series.find(s=>s.p&&!s.aus)||{}).c||'#5d6b77'; c.fillStyle=pc;
    for(let i=0;i<=4;i++){ const v=pLo+(pHi-pLo)*i/4; c.fillText((o.fmtP||String)(v),xp,YP(v)+3); } c.fillStyle='#5d6b77'; }
  c.textAlign='center'; const span=x1-x0; const tst=[600,900,1800,3600,7200,10800,21600,43200,86400].find(v=>span/v<=(W-L-R)/62)||86400; const tzo=new Date().getTimezoneOffset()*60;
  for(let t=Math.ceil((x0-tzo)/tst)*tst+tzo; t<=x1; t+=tst){ const d=new Date(t*1000); const x=X(t); c.strokeStyle='#1c252e'; c.beginPath(); c.moveTo(x,T); c.lineTo(x,H-B); c.stroke(); c.fillText(d.getHours()===0&&d.getMinutes()===0?d.toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit'}):String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0'),x,H-8); }
  if(o.now&&o.now>x0&&o.now<x1){ c.strokeStyle='rgba(245,165,36,.6)'; c.setLineDash([3,4]); c.beginPath(); c.moveTo(X(o.now),T); c.lineTo(X(o.now),H-B); c.stroke(); c.setLineDash([]); }
  if(lo<0){ c.strokeStyle='#33414d'; c.beginPath(); c.moveTo(L,Y(0)); c.lineTo(W-R,Y(0)); c.stroke(); }
  for(const s of o.series){ if(s.aus) continue; const yf=s.p?YP:s.r?YR:Y; c.strokeStyle=s.c; c.lineWidth=s.w||1.6; c.setLineDash(s.dash||[]); c.beginPath(); let pen=false, px=null;
    for(let i=0;i<xs.length;i++){ const v=s.v[i]; if(v==null||(px!=null&&xs[i]-px>(o.lueckeS||300))){ pen=false; } if(v==null){ px=null; continue; }
      const x=X(xs[i]), y=yf(v); if(!pen){ c.moveTo(x,y); pen=true; } else if(s.step){ c.lineTo(x,c._ly); c.lineTo(x,y); } else c.lineTo(x,y); c._ly=y; px=xs[i]; }
    c.stroke(); c.setLineDash([]); }
  cv._geo={X,xs,o,L,R,W,x0,x1};
  if(!cv._tip){ cv._tip=true; const h=ev=>{ const g=cv._geo; if(!g){ tip.style.display='none'; return; } const rect=cv.getBoundingClientRect();
      const mx=(ev.touches?ev.touches[0].clientX:ev.clientX)-rect.left; const t=g.x0+(mx-g.L)/(g.W-g.L-g.R)*(g.x1-g.x0); let bi=0,bd=1e18;
      g.xs.forEach((x,i)=>{ const d=Math.abs(x-t); if(d<bd){bd=d;bi=i;} });
      const d=new Date(g.xs[bi]*1000); let html=`<b>${d.toLocaleString('de-DE',{weekday:'short',hour:'2-digit',minute:'2-digit'})}</b>`;
      for(const s of g.o.series){ if(s.aus) continue; const v=s.v[bi]; html+=`<br><span style="color:${s.c}">■</span> ${esc(s.n)}: ${v==null?'–':(s.p?(g.o.fmtP||String)(v):s.r?g.o.fmtR(v):g.o.fmtL(v,true))}`; }
      tip.innerHTML=html; tip.style.display='block'; const x=Math.min(mx+14,rect.width-tip.offsetWidth-4); tip.style.left=Math.max(0,x)+'px'; tip.style.top='12px'; };
    cv.addEventListener('mousemove',h); cv.addEventListener('touchstart',h,{passive:true}); cv.addEventListener('mouseleave',()=>tip.style.display='none'); }
}
function barChart(cv,tip,o){
  // o: {labels:[..], stacks:[{n,c,v:[]}], fmt}
  const [c,W,H]=canvasCtx(cv); const L=66,R=10,T=10,B=24; c.clearRect(0,0,W,H);
  const n=o.labels.length; if(!n){ cv._geo=null; c.fillStyle='#5d6b77'; c.font='12px ui-monospace,monospace'; c.fillText('noch keine Tage erfasst',L+10,T+20); return; }
  let hi=0, lo=0; for(let i=0;i<n;i++){ let p=0,m=0; for(const s of o.stacks){ const v=s.v[i]||0; if(v>0) p+=v; else m+=v; } hi=Math.max(hi,p); lo=Math.min(lo,m); }
  if(hi-lo<=0) hi=1; const st=niceStep((hi-lo)/5); hi=Math.ceil(hi/st)*st; lo=Math.floor(lo/st)*st; const Y=v=>T+(H-T-B)*(1-(v-lo)/(hi-lo));
  c.strokeStyle='#26313b'; c.fillStyle='#5d6b77'; c.font='10.5px ui-monospace,monospace'; c.textAlign='right';
  for(let v=lo; v<=hi+1e-9; v+=st){ const y=Y(v); c.beginPath(); c.moveTo(L,y); c.lineTo(W-R,y); c.stroke(); c.fillText(o.fmt(v),L-6,y+3); }
  const bw=(W-L-R)/n; c.textAlign='center';
  for(let i=0;i<n;i++){ let p=0,m=0; const x=L+i*bw+bw*0.15, w=bw*0.7;
    for(const s of o.stacks){ const v=s.v[i]||0; if(!v) continue; c.fillStyle=s.c; if(v>0){ c.fillRect(x,Y(p+v),w,Y(p)-Y(p+v)); p+=v; } else { c.fillRect(x,Y(m),w,Y(m+v)-Y(m)); m+=v; } }
    if(n<=16||i%Math.ceil(n/16)===0){ c.fillStyle='#5d6b77'; c.fillText(o.labels[i],L+i*bw+bw/2,H-8); } }
  cv._geo={o,L,R,W,bw,n};
  if(!cv._tip){ cv._tip=true; const h=ev=>{ const g=cv._geo; if(!g){ tip.style.display='none'; return; } const rect=cv.getBoundingClientRect(); const mx=(ev.touches?ev.touches[0].clientX:ev.clientX)-rect.left;
      const i=Math.floor((mx-g.L)/g.bw); if(i<0||i>=g.n){ tip.style.display='none'; return; }
      let html=`<b>${esc(g.o.titel?g.o.titel[i]:g.o.labels[i])}</b>`; let sum=0; for(const s of g.o.stacks){ const v=s.v[i]||0; if(!v) continue; sum+=v; html+=`<br><span style="color:${s.c}">■</span> ${esc(s.n)}: ${g.o.fmt(v,true)}`; }
      html+=`<br>Summe: ${g.o.fmt(sum,true)}`; tip.innerHTML=html; tip.style.display='block'; tip.style.left=Math.max(0,Math.min(mx+14,rect.width-tip.offsetWidth-4))+'px'; tip.style.top='12px'; };
    cv.addEventListener('mousemove',h); cv.addEventListener('touchstart',h,{passive:true}); cv.addEventListener('mouseleave',()=>tip.style.display='none'); }
}
const fmtW=(v,lang)=>Math.abs(v)>=1000?nf(v/1000,lang?2:1)+' kW':nf(v)+' W';

// ---------- Verlauf ----------
// Verlauf: Farbtöne deutlich auseinander (gelb, türkis, orange, violett, blau, grau, grün, pink)
const VF={pv:'#facc15',haus:'#2dd4bf',wp:'#f97316',akku:'#a78bfa',netz:'#3b82f6',soc:'#cbd5e1',p_haus:'#84cc16',p_wp:'#f472b6'};
let vH=24, VER=null; const VAUS=new Set(JSON.parse(lsGet('ed_vaus')||'[]'));
document.querySelectorAll('#rngV button').forEach(b=>b.onclick=()=>{ vH=+b.dataset.h; document.querySelectorAll('#rngV button').forEach(x=>x.classList.toggle('on',x===b)); loadVerlauf(); });
async function loadVerlauf(){ try{ const r=await fetch('api/verlauf?h='+vH,{cache:'no-store'}); VER=await r.json(); drawVerlauf(); }catch(e){} }
function drawVerlauf(){
  if(!VER) return; const P=VER.punkte, xs=P.map(p=>p[0]); const col=i=>P.map(p=>p[i]);
  const ser=[{k:'pv',n:'PV',c:VF.pv,v:col(1),w:2},{k:'haushalt',n:'Haushalt',c:VF.haus,v:col(2),w:2},{k:'wp',n:'Wärmepumpe',c:VF.wp,v:col(3),w:2},
    {k:'akku',n:'Speicher (+ laden)',c:VF.akku,v:col(4),w:2},{k:'netz',n:'Netz (+ Bezug)',c:VF.netz,v:col(5),w:2},{k:'soc',n:'Ladezustand',c:VF.soc,v:col(6),r:true,dash:[2,3],w:1.4},
    {k:'p_haus',n:'Preis '+tName('haus'),c:VF.p_haus,v:col(7),p:true,step:true,dash:[7,4],w:1.6},{k:'p_wp',n:'Preis '+tName('wp'),c:VF.p_wp,v:col(8),p:true,step:true,dash:[7,4],w:1.6}];
  ser.forEach(s=>s.aus=VAUS.has(s.k));
  $('lgV').innerHTML=ser.map(s=>`<span data-k="${s.k}" class="${s.aus?'off':''}"><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join('');
  document.querySelectorAll('#lgV span').forEach(sp=>sp.onclick=()=>{ const k=sp.dataset.k; VAUS.has(k)?VAUS.delete(k):VAUS.add(k); lsSet('ed_vaus',JSON.stringify([...VAUS])); drawVerlauf(); });
  lineChart($('cvV'),$('tipV'),{xs,series:ser,fmtL:fmtW,fmtR:v=>nf(v)+' %',rMin:0,rMax:100,fmtP:v=>nf(v,1)+' ct',x0:Date.now()/1000-vH*3600,x1:Date.now()/1000});
}

// ---------- Verbrauch ----------
let bZ='heute', BIL=null, TAGE=null, tgMode='bereich';
document.querySelectorAll('#rngB button').forEach(b=>b.onclick=()=>{ bZ=b.dataset.z; document.querySelectorAll('#rngB button').forEach(x=>x.classList.toggle('on',x===b)); loadBilanz(); });
document.querySelectorAll('#tgMode button').forEach(b=>b.onclick=()=>{ tgMode=b.dataset.m; document.querySelectorAll('#tgMode button').forEach(x=>x.classList.toggle('on',x===b)); drawTage(); });
async function loadBilanz(){ try{ const r=await fetch('api/bilanz?zeitraum='+bZ,{cache:'no-store'}); BIL=await r.json(); renderBilanz(); }catch(e){} }
function renderBilanz(){
  const b=BIL; if(!b||!D) return; const M=matrixAusTag(b); const sv={}, qv={}; let verbr=0;
  for(const q in M) for(const s in M[q]){ const v=M[q][s]; sv[s]=(sv[s]||0)+v; qv[q]=(qv[q]||0)+v; if(VERBR(s)) verbr+=v; }
  let eigen=0; for(const s in sv) if(VERBR(s)) eigen+=((M.pv||{})[s]||0)+((M.akku||{})[s]||0);
  const kos=b.kosten.haus+b.kosten.wp, grund=b.grundpreis.haus+b.grundpreis.wp; const vermieden=Object.values(b.v||{}).reduce((a,x)=>a+x,0);
  const k=(t,c,v,s)=>`<div class="panel kpi"><div class="l"><i style="background:${c}"></i>${t}</div><div class="v">${v}</div><div class="s">${s||''}</div></div>`;
  $('bKpis').innerHTML=k('Verbrauch','#2dd4bf',kwh(verbr),'Haushalt + Wärmepumpe')+k('Eigenversorgung','#f5a524',verbr>0?nf(100*eigen/verbr)+'<small>%</small>':'–','aus PV und Speicher: '+kwh(eigen,false))
    +k('Netz · '+esc(tName('haus')),'#60a5fa',kwh(b.netz.haus),eur(b.kosten.haus,false)+(b.mittelpreis.haus?' · Ø '+nf(b.mittelpreis.haus,1)+' ct':''))
    +k('Netz · '+esc(tName('wp')),'#f472b6',kwh(b.netz.wp),eur(b.kosten.wp,false)+(b.mittelpreis.wp?' · Ø '+nf(b.mittelpreis.wp,1)+' ct':''))
    +k('Einspeisung','#4ade80',kwh(b.einsp_wh),'Erlös '+eur(b.erloes,false))+k('Kosten','#f26d6d',eur(kos+grund),'Arbeit '+eur(kos,false)+' · Grund '+eur(grund,false));
  const rows=[];
  for(const s of SORD){ if(!(sv[s]>0)) continue; const parts={}; let tot=0; for(const q of QORD){ const v=(M[q]||{})[s]||0; parts[q]=v; tot+=v; }
    const kosten=(b.k||{})[s]||0, verm=(b.v||{})[s]||0; const netz=(parts.netz_haus||0)+(parts.netz_wp||0);
    const gp=gruppeVon(s);
    rows.push(`<tr><td class="l"><span class="sw2" style="background:${SF[s]}"></span>${esc(sName(s))}${gp?` <span class="badge">${esc(gp)}</span>`:''}</td><td>${kwh(sv[s],false)}</td><td>${mixBar(parts,tot)}</td><td>${pct(parts.pv,tot)}</td><td>${pct(parts.akku,tot)}</td><td>${pct(netz,tot)}</td><td>${VERBR(s)||s==='akku'?eur(kosten,false):'–'}</td><td>${netz>0?nf(kosten/(netz/1000)*100,1)+' ct':'–'}</td><td>${VERBR(s)?eur(verm,false):'–'}</td></tr>`); }
  $('bTab').innerHTML='<tr><th>Bereich</th><th>Energie</th><th>Herkunft</th><th>PV</th><th>Speicher</th><th>Netz</th><th>Netzkosten</th><th>Ø Preis</th><th>vermieden</th></tr>'+(rows.join('')||'<tr><td colspan="9" class="t">Für diesen Zeitraum ist noch nichts erfasst.</td></tr>');
  $('bInfo').textContent=b.tage?(b.tage+' Tag'+(b.tage>1?'e':'')+' · erfasst '+nf(b.dauer_s/3600,1)+' h'):'';
  sankey($('bSankey'),M,v=>kwh(v,false)); drawGruppenWoher();
  const R=D.rollen||{}; const zr=[];
  for(const z of ['z1','z2']){ if(!D.aktiv[z]) continue; const zz=(b.z||{})[z]; const rolle=R[z];
    const ber=rolle==='netz'?[(qv.netz_haus||0)+(qv.netz_wp||0),b.einsp_wh]:rolle==='wp'?[b.netz.wp,null]:[null,null];
    zr.push(`<tr><td class="l">${esc(sName(z))} <span class="small">(${esc({netz:'Netzanschluss',wp:'WP-Zweig',haus:'Haushaltszweig',aus:'–'}[rolle]||rolle)})</span></td><td>${zz?nf(zz.bezug,2)+' kWh':'–'}</td><td>${ber[0]!=null&&!isNaN(ber[0])?kwh(ber[0],false):'–'}</td><td>${zz?nf(zz.einsp,2)+' kWh':'–'}</td><td>${ber[1]!=null?kwh(ber[1],false):'–'}</td></tr>`); }
  $('zTab').innerHTML='<tr><th>Zähler</th><th>Bezug Stand</th><th>berechnet</th><th>Einsp. Stand</th><th>berechnet</th></tr>'+(zr.join('')||'<tr><td colspan="5" class="t">keine Zähler aktiv</td></tr>');
}
async function loadTage(){ try{ const r=await fetch('api/tage?n=31',{cache:'no-store'}); TAGE=(await r.json()).tage; drawTage(); }catch(e){} }
function drawTage(){
  if(!TAGE) return; const labels=TAGE.map(t=>t.tag.slice(8,10)+'.'+t.tag.slice(5,7)+'.'); let stacks, fmt;
  if(tgMode==='kosten'){ stacks=[{n:tName('haus'),c:'#60a5fa',v:TAGE.map(t=>t.kosten.haus)},{n:tName('wp'),c:'#f472b6',v:TAGE.map(t=>t.kosten.wp)},{n:'Einspeiseerlös',c:'#4ade80',v:TAGE.map(t=>-t.erloes)}];
    fmt=(v)=>nf(v,2)+' €'; }
  else if(tgMode==='herkunft'){ stacks=QORD.map(q=>({n:qName(q),c:QF[q],v:TAGE.map(t=>(t.quellen[q]||0)/1000)})).filter(s=>s.v.some(x=>x>0)); fmt=v=>nf(v,1)+' kWh'; }
  else { const keys=SORD.filter(s=>VERBR(s)&&TAGE.some(t=>t.verbrauch[s]>0)); stacks=keys.map(s=>({n:sName(s),c:SF[s],v:TAGE.map(t=>(t.verbrauch[s]||0)/1000)})); fmt=v=>nf(v,1)+' kWh'; }
  if(tgMode!=='kosten'){ let mx=0; TAGE.forEach((t,i)=>{ let su=0; stacks.forEach(st=>su+=st.v[i]||0); mx=Math.max(mx,su); }); const d=mx<1?2:1; fmt=v=>nf(v,d)+' kWh'; }
  $('lgT').innerHTML=stacks.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join('');
  barChart($('cvT'),$('tipT'),{labels,stacks,fmt,titel:TAGE.map(t=>new Date(t.tag+'T12:00:00').toLocaleDateString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit'}))});
}

// ---------- Kosten ----------
let PREISE=null, KH=null, KM=null;
async function loadPreise(){ try{ const r=await fetch('api/preise',{cache:'no-store'}); PREISE=await r.json(); drawPreise(); renderKarten(); }catch(e){} }
let MON=null, moMode='kwh';
document.querySelectorAll('#moMode button').forEach(b=>b.onclick=()=>{ moMode=b.dataset.m; document.querySelectorAll('#moMode button').forEach(x=>x.classList.toggle('on',x===b)); drawMonate(); });
async function loadMonate(){ try{ const r=await fetch('api/monate?n=13',{cache:'no-store'}); MON=(await r.json()).monate; drawMonate(); drawGruppen(); }catch(e){} }
function monatLang(m){ const n=['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember']; return n[+m.slice(5)-1]+' '+m.slice(0,4); }
let grMode='kwh';
document.querySelectorAll('#grMode button').forEach(b=>b.onclick=()=>{ grMode=b.dataset.m; document.querySelectorAll('#grMode button').forEach(x=>x.classList.toggle('on',x===b)); drawGruppen(); });
const GRF=['#2dd4bf','#facc15','#f472b6','#60a5fa','#a3e635','#fb923c','#c084fc','#f87171','#e2e8f0','#22d3ee'];
// Gruppe einer Senke (wie Server: „wp“ erbt die Gruppe von WP innen); eingetragene Gruppen aus der aktuellen Konfiguration
function gruppeVon(z){ if(z==='wp') z='wp_innen'; return ((D&&D.gruppen)||{})[z]||''; }
function gruppenListe(){ const n=new Set(Object.values((D&&D.gruppen)||{}).filter(Boolean)); if(MON) MON.forEach(m=>Object.keys(m.gruppen||{}).forEach(g=>{ if(g!=='ohne Gruppe') n.add(g); })); return [...n].sort(); }
function drawGruppen(){
  if(!MON) return; const namen=new Set(gruppenListe()); MON.forEach(m=>Object.keys(m.gruppen||{}).forEach(g=>namen.add(g)));
  const gl=[...namen].filter(g=>g!=='ohne Gruppe').sort(); if(namen.has('ohne Gruppe')) gl.push('ohne Gruppe');
  const farbe=(g,i)=>g==='ohne Gruppe'?'#5d6b77':GRF[i%GRF.length];
  const labels=MON.map(m=>monatLang(m.monat).slice(0,3)+' '+m.monat.slice(2,4));
  const stacks=gl.map((g,i)=>({n:g,c:farbe(g,i),v:MON.map(m=>{ const x=(m.gruppen||{})[g]; return x?(grMode==='kwh'?x.kwh:x.kosten):0; })}));
  $('lgG').innerHTML=stacks.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join('');
  barChart($('cvG'),$('tipG'),{labels,stacks,titel:MON.map(m=>monatLang(m.monat)),fmt:grMode==='kwh'?(v=>nf(v,v<10?2:0)+' kWh'):(v=>nf(v,2)+' €')});
  if(!gl.length){ $('grTab').innerHTML='<tr><td class="t">Noch keine Monatswerte erfasst.</td></tr>'; return; }
  const zelle=x=>x?`<td>${nf(x.kwh,1)} kWh<br><span class="small">${nf(x.kosten,2)} € · ${x.eigen_pct==null?'–':nf(x.eigen_pct)+' % eigen'}</span></td>`:'<td>–</td>';
  const mitglieder=g=>{ const s=new Set(); MON.forEach(m=>((m.gruppen||{})[g]||{senken:[]}).senken.forEach(z=>s.add(z)));
    if(g!=='ohne Gruppe') Object.entries((D&&D.gruppen)||{}).forEach(([mid,x])=>{ if(x===g) s.add(mid); }); return [...s].map(sName).join(', ')||'–'; };
  $('grTab').innerHTML='<tr><th>Monat</th>'+gl.map((g,i)=>`<th title="${esc(mitglieder(g))}"><span class="sw2" style="background:${farbe(g,i)}"></span>${esc(g)}</th>`).join('')+'</tr>'+
    [...MON].reverse().map(m=>`<tr><td class="l">${esc(monatLang(m.monat))} <span class="small">${m.tage} T.</span></td>${gl.map(g=>zelle((m.gruppen||{})[g])).join('')}</tr>`).join('')+
    '<tr><td class="l small">enthält</td>'+gl.map(g=>`<td class="small" style="white-space:normal">${esc(mitglieder(g))}</td>`).join('')+'</tr>';
  drawGruppenWoher();
}
// „Woher kam der Strom?“ je Gruppe: oben der gewählte Zeitraum (wie das große Diagramm), darunter je Monat
function drawGruppenWoher(){
  const el=$('grWoher'); if(!el||!D) return; const gl=gruppenListe();
  if(!gl.length){ el.innerHTML=''; return; }
  const rng=document.querySelector('#rngB button.on'); const zr=rng?rng.textContent.trim():'';
  const M=BIL?matrixAusTag(BIL):{};
  el.innerHTML=gl.map((g,i)=>`<div class="panel"><div class="ph"><b>Woher kam der Strom? · ${esc(g)}</b><span class="r" id="gwS${i}"></span></div>
      <div class="pb sankey" id="gwK${i}"></div>
      <div class="legend" id="gwL${i}"></div>
      <div class="pb" style="padding-top:0"><div class="small" style="margin-bottom:4px">je Monat</div><div class="chartwrap" style="height:190px"><canvas id="gwC${i}"></canvas><div class="tip" id="gwT${i}"></div></div></div></div>`).join('');
  gl.forEach((g,i)=>{
    const Mg={}; let sum=0, eig=0;
    for(const q in M) for(const z in M[q]){ if(!VERBR(z)||gruppeVon(z)!==g) continue; const v=M[q][z]; if(!(v>0)) continue; (Mg[q]=Mg[q]||{})[z]=v; sum+=v; if(q==='pv'||q==='akku') eig+=v; }
    $('gwS'+i).textContent=zr+(sum>0?' · '+kwh(sum,false)+' · '+nf(100*eig/sum)+' % eigen':'');
    if(sum>0) sankey($('gwK'+i),Mg,v=>kwh(v,false)); else $('gwK'+i).innerHTML=`<div class="empty">${esc(zr||'Zeitraum')}: noch kein Verbrauch dieser Gruppe erfasst.</div>`;
    if(!MON) return;
    const stacks=QORD.map(q=>({n:qName(q),c:QF[q],v:MON.map(m=>((((m.gruppen||{})[g]||{}).quellen||{})[q])||0)})).filter(x=>x.v.some(v=>v>0));
    $('gwL'+i).innerHTML=stacks.map(x=>`<span><i style="background:${x.c}"></i>${esc(x.n)}</span>`).join('');
    barChart($('gwC'+i),$('gwT'+i),{labels:MON.map(m=>monatLang(m.monat).slice(0,3)+' '+m.monat.slice(2,4)),stacks,titel:MON.map(m=>monatLang(m.monat)),fmt:v=>nf(v,v<10?2:1)+' kWh'}); });
}
function drawMonate(){
  if(!MON) return; const labels=MON.map(m=>monatLang(m.monat).slice(0,3)+' '+m.monat.slice(2,4));
  const stacks=[['haus','#60a5fa'],['wp','#f472b6']].map(([t,c])=>({n:tName(t),c,v:MON.map(m=>moMode==='kwh'?m.tarife[t].kwh:m.tarife[t].summe)}));
  $('lgM').innerHTML=stacks.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join('');
  barChart($('cvM'),$('tipM'),{labels,stacks,titel:MON.map(m=>monatLang(m.monat)),fmt:moMode==='kwh'?(v=>nf(v,v<10?2:0)+' kWh'):(v=>nf(v,2)+' €')});
  const th=t=>`<th>${esc(tName(t))} kWh</th><th>Arbeit</th><th>Grund</th><th>Summe</th><th>Ø ct</th>`;
  const td=x=>`<td>${nf(x.kwh,1)}</td><td>${nf(x.arbeit,2)} €</td><td>${nf(x.grund,2)} €</td><td><b>${nf(x.summe,2)} €</b></td><td>${x.mittel_ct==null?'–':nf(x.mittel_ct,1)}</td>`;
  const rows=[...MON].reverse().map(m=>`<tr><td class="l">${esc(monatLang(m.monat))} <span class="small">${m.tage} T.</span></td>${td(m.tarife.haus)}${td(m.tarife.wp)}<td>${nf(m.tarife.haus.summe+m.tarife.wp.summe,2)} €</td><td>${nf(m.einsp_kwh,1)} kWh · ${nf(m.erloes,2)} €</td></tr>`);
  const sum=k=>MON.reduce((a,m)=>a+m.tarife.haus[k]+m.tarife.wp[k],0);
  $('moTab').innerHTML=`<tr><th>Monat</th>${th('haus')}${th('wp')}<th>Gesamt</th><th>Einspeisung</th></tr>`+(rows.join('')||'<tr><td colspan="13" class="t">Noch keine Monate erfasst.</td></tr>')
    +(MON.length>1?`<tr><td class="l"><b>Summe</b></td><td colspan="10"></td><td><b>${nf(sum('summe'),2)} €</b></td><td></td></tr>`:'');
}
async function loadKosten(){ loadMonate(); try{ const [a,b]=await Promise.all([fetch('api/bilanz?zeitraum=heute',{cache:'no-store'}),fetch('api/bilanz?zeitraum=monat',{cache:'no-store'})]); KH=await a.json(); KM=await b.json(); renderKarten(); }catch(e){} }
function tagStat(kurve){ if(!PREISE||!kurve) return null; const a=PREISE.von, e=a+86400; const v=kurve.filter(x=>x[0]<e&&x[1]>a).map(x=>x[2]); if(!v.length) return null; return {min:Math.min(...v),max:Math.max(...v),mittel:v.reduce((s,x)=>s+x,0)/v.length}; }
function renderKarten(){
  if(!D) return; const out=[];
  for(const [t,c] of [['haus','#60a5fa'],['wp','#f472b6']]){ const T=D.tarife[t]; const st=PREISE&&PREISE.tarife[t]?tagStat(PREISE.tarife[t].kurve):null;
    const q={boerse:'Börsenpreis + Aufschlag',fest:'fester Preis',mqtt:'Preis per MQTT',ersatz:'ERSATZPREIS (Börse/MQTT fehlt)'}[T.quelle]||'';
    out.push(`<div class="panel tk"><div class="ph"><b style="color:${c}">● Vertrag ${t==='haus'?'Haushalt':'Wärmepumpe'}</b><span class="r">${T.laedt_speicher?'<span class="badge warn">lädt Speicher</span>':''}</span></div><div class="pb">
      <div class="nm">${esc(T.name)}</div><div class="art">${esc(q)}</div><div class="v">${ct(T.preis,2)}<small>/kWh jetzt</small></div>
      <dl class="kv"><dt>Heute</dt><dd>${st?nf(st.min,1)+' – '+nf(st.max,1)+' ct · Ø '+nf(st.mittel,1)+' ct':'–'}</dd>
      <dt>Netzbezug heute</dt><dd>${KH?kwh(KH.netz[t],false)+' · '+eur(KH.kosten[t],false):'–'}</dd>
      <dt>Ø bezahlt heute</dt><dd>${KH&&KH.netz[t]>0?nf(KH.kosten[t]/(KH.netz[t]/1000)*100,2)+' ct/kWh':'–'}</dd>
      <dt>Monat</dt><dd>${KM?kwh(KM.netz[t],false)+' · '+eur(KM.kosten[t]+KM.grundpreis[t],false):'–'}</dd>
      <dt></dt><dd class="small">${KM&&KM.grundpreis[t]?'inkl. Grundpreis '+eur(KM.grundpreis[t],false):''}</dd></dl></div></div>`); }
  const ver=a=>a?Object.values(a.v||{}).reduce((s,x)=>s+x,0):null;
  out.push(`<div class="panel tk"><div class="ph"><b style="color:#4ade80">● Einspeisung und Ersparnis</b></div><div class="pb">
    <div class="nm">${nf(D.einspeisung_ct,2)} ct/kWh Vergütung</div><div class="art">vermieden = was PV- und Speicherstrom sonst gekostet hätte</div>
    <div class="v">${eur(ver(KH))}<small>heute vermieden</small></div>
    <dl class="kv"><dt>Einspeisung heute</dt><dd>${KH?kwh(KH.einsp_wh,false)+' · '+eur(KH.erloes,false):'–'}</dd>
    <dt>Monat vermieden</dt><dd>${KM?eur(ver(KM),false):'–'}</dd><dt>Monat Einspeisung</dt><dd>${KM?kwh(KM.einsp_wh,false)+' · '+eur(KM.erloes,false):'–'}</dd></dl></div></div>`);
  $('tKarten').innerHTML=out.join('');
}
function drawPreise(){
  if(!PREISE) return; const ser=[]; const xsSet=new Set();
  for(const t of ['haus','wp']) for(const k of PREISE.tarife[t].kurve){ xsSet.add(k[0]); xsSet.add(k[1]-1); }
  const xs=[...xsSet].sort((a,b)=>a-b);
  for(const [t,c] of [['haus',VF.p_haus],['wp',VF.p_wp]]){ const K=PREISE.tarife[t].kurve; ser.push({n:PREISE.tarife[t].name,c,step:true,w:2,v:xs.map(x=>{ const s=K.find(k=>k[0]<=x&&x<k[1]); return s?s[2]:null; })}); }
  $('lgP').innerHTML=ser.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join('');
  $('pInfo').textContent=PREISE.boerse?'Börsenpreise geladen':'keine Börsenpreise (Internet?)';
  lineChart($('cvP'),$('tipP'),{xs,series:ser,fmtL:(v)=>nf(v,1)+' ct',x0:PREISE.von,x1:PREISE.bis,now:PREISE.jetzt,lueckeS:4000});
}

// ---------- Heizung ----------
function kvRow(l,v){ return `<dt>${esc(l)}</dt><dd>${v}</dd>`; }
function wv(x,d=1,u){ if(!x) return '–'; if(x.t!=null&&(x.v==null||typeof x.v==='string')) return esc(x.t); if(typeof x.v==='number') return nf(x.v,d)+' '+esc(u!=null?u:(x.u||'')); return esc(x.v==null?'–':x.v); }
function renderHz(){
  if(!D) return; const W=D.wp;
  if(!W){ $('wpKv').innerHTML='<div class="empty">Wärmepumpe noch nicht eingerichtet – <a href="#set/wp">Einstellungen → Wärmepumpe</a></div>'; }
  else { $('wpKv').innerHTML=kvRow('Betrieb',wv(W.betrieb))+kvRow('Außentemperatur',wv(W.aussen,1,'°C'))+kvRow('Vorlauf / Soll',wv(W.vorlauf,1,'°C')+' / '+wv(W.vorlauf_soll,1,'°C'))
    +kvRow('Rücklauf',wv(W.ruecklauf,1,'°C'))+kvRow('Warmwasser / Soll',wv(W.ww,1,'°C')+' / '+wv(W.ww_soll,1,'°C'))+kvRow('Raum / Soll',wv(W.hk_raum,1,'°C')+' / '+wv(W.hk_raum_soll,1,'°C'))
    +kvRow('Heizleistung (geschätzt)',wv(W.th_leistung,0,'W'))+kvRow('Arbeitszahl jetzt / heute',wv(W.cop_aktuell,2,'')+' / '+wv(W.cop_heute,2,''))+kvRow('JAZ (12 Monate)',wv(W.jaz,2,''))
    +kvRow('Heizstab',wv(W.heizstab_status))+kvRow('Meldungen',wv(W.meldungen,0,'')); }
  const F=D.fluss, s=F?F.senken:{}; const gw=W&&W.el_leistung?W.el_leistung.v:null;
  const wpSelbst=F?(F.werte.waermepumpe!=null?F.werte.waermepumpe:F.werte.wp):null;
  $('wpEl').innerHTML=kvRow('Gemessen gesamt',pw(wpSelbst))+(F&&Math.abs(F.werte.wp-wpSelbst)>1?kvRow('WP-Zähler gesamt (mit parallelen Verbrauchern)',pw(F.werte.wp)):'')+kvRow(sName('wp_innen'),pw(s.wp_innen))+kvRow(sName('wp_aussen'),pw(s.wp_aussen))+kvRow('Laut Gateway (Verdichter + Heizstab)',pw(gw))
    +kvRow('Herkunft jetzt',F?(()=>{ const p={}; let t=0; for(const q of QORD){ const v=['wp','wp_innen','wp_aussen'].reduce((a,k)=>a+((F.matrix[q]||{})[k]||0),0); p[q]=v; t+=v; } return t>0?QORD.filter(q=>p[q]>0).map(q=>esc(qName(q))+' '+nf(100*p[q]/t)+' %').join(' · '):'–'; })():'–');
  $('wpElNote').textContent=gw!=null&&wpSelbst>0?'Differenz Messung − Gateway: '+pws(wpSelbst-gw)+' (Pumpen, Regelung, Lüfter, Verluste)':'';
  if(!D.heizung_aktiv){ $('fbh').innerHTML=''; return; }
  const H=(D.heizung||[]).filter(g=>!g.ausgeblendet);
  if(!H.length){ $('fbh').innerHTML='<div class="panel" style="grid-column:1/-1"><div class="ph"><b>Fußbodenheizung</b></div><div class="pb"><div class="empty">Noch keine Aktoren mit Ventilen empfangen. Basis-Topic der HmIP-MQTT-Bridge unter Einstellungen → Messstellen prüfen (MQTT muss verbunden sein).</div></div></div>'; return; }
  // je Wohnung ein eigener Bereich; nicht zugeordnete Regler danach
  const gruppen=[...['wohnung1','wohnung2'].map(w=>({w,G:H.filter(g=>g.wohnung===w)})).filter(x=>x.G.length),{w:'',G:H.filter(g=>!g.wohnung)}].filter(x=>x.G.length);
  const zonenHtml=g=>g.wartet?`<div class="small" style="margin:4px 0 6px">${esc(g.name)} · wartet auf Daten vom Topic <span class="topic">${esc(g.topic)}</span></div>`:`<div class="small" style="margin:4px 0 6px">${esc(g.name)}${g.raum?' · '+esc(g.raum):''} · Ø Ventil ${g.mittel==null?'–':nf(g.mittel)+' %'} · ${g.offen}/${g.zonen.length} offen${g.zeit?' · '+uhr(g.zeit):''} ${g.verfuegbar?'':'<span class="badge err">nicht erreichbar</span>'}</div>
    ${g.zonen.map(z=>`<div class="zone"><span>${esc(z.name)}</span><div class="vb"><i style="width:${Math.max(0,Math.min(100,z.ventil||0))}%"></i></div><b>${z.ventil==null?'–':nf(z.ventil)+' %'}</b><small>${z.temp!=null?nf(z.temp,1)+' °C':esc(z.status||'')}</small></div>`).join('')}`;
  $('fbh').innerHTML=gruppen.map(({w,G},gi)=>{
    const alle=G.flatMap(g=>g.zonen.map(z=>z.ventil)).filter(v=>v!=null); const mittel=alle.length?alle.reduce((a,b)=>a+b,0)/alle.length:null;
    const strom=w&&D.aktiv[w]&&F&&F.senken[w]!=null?' · Strom '+pws(F.senken[w]):'';
    const titel=w?esc(sName(w))+' · Fußbodenheizung':'Fußbodenheizung · keiner Wohnung zugeordnet';
    return `<div class="panel${gruppen.length%2&&gi===gruppen.length-1?' voll':''}"><div class="ph"><b>${titel}</b><span class="r">Ø ${mittel==null?'–':nf(mittel)+' %'}${strom}</span></div><div class="pb">${G.map(zonenHtml).join('<div style="height:12px"></div>')}
      ${w?'':'<div class="note">Zuordnung zur Wohnung unter Einstellungen → Messstellen → Fußbodenheizung.</div>'}</div></div>`; }).join('');
}

// ---------- Reiter Diagramme (Format MQTT-Dashboard-MK4) ----------
let RD=null, RDDAT={}, RDH=Number(lsGet('ed_rd_h'))||0, RDCOLS=Number(lsGet('ed_rd_cols'))||0, RDGRP=lsGet('ed_rd_grp')||'', RDAUS={}, RDHOV=null, RDED=null;
try{ RDAUS=JSON.parse(lsGet('ed_rd_aus')||'{}')||{}; }catch(e){}
const RDZ=[1,6,12,24,48,72], RDFARB=['#ff9142','#3ddc97','#4aa3ff','#ff5d5d','#e8b23d','#b38cff','#2ed3d3','#ff7ac6','#9aa5b1','#7bd88f','#c49a6c','#5b8cff'];
const rdZahl=(v)=>{ if(v==null||!isFinite(v)) return '–'; const a=Math.abs(v); return Number(v).toLocaleString('de-DE',{maximumFractionDigits:a>=100?0:a>=10?1:a>=1?2:3}); };
async function loadRd(){
  try{ const r=await fetch('api/reiter?stunden='+(RDH||0),{cache:'no-store'}); const j=await r.json();
    RD=j.reiter; RDDAT={}; (j.daten||[]).forEach(d=>RDDAT[d.id]=d); if(!RDH) RDH=RD.standard_h; rdBauen(); }catch(e){}
}
function rdSerAchsen(c,ser){ const first=ser.length?(ser[0].einheit||''):''; let anyL=false;
  const out=ser.map(s=>{ const a=s.achse==='rechts'?'R':s.achse==='links'?'L':((s.einheit||'')===first?'L':'R'); if(a==='L') anyL=true; return a; });
  return anyL?out:out.map(()=>'L'); }
function rdBauen(){
  if(!RD) return; const cols=RDCOLS||RD.spalten||2;
  $('dgRng').innerHTML=RDZ.map(h=>`<button data-h="${h}" class="${h===RDH?'on':''}">${h} h</button>`).join('');
  $('dgSp').innerHTML=[1,2,3,4].map(c=>`<button data-c="${c}" class="${c===cols?'on':''}" title="${c} Spalte${c>1?'n':''}">${'▮'.repeat(c)}</button>`).join('');
  const gr=RD.gruppen; if(RDGRP&&RDGRP!=='-'&&!gr.some(g=>g.id===RDGRP)) RDGRP='';
  $('dgFilter').innerHTML='<option value="">Alle Gruppen</option>'+gr.map(g=>`<option value="${esc(g.id)}">${esc(g.name)}</option>`).join('')+(RD.diagramme.some(d=>!d.gruppe)&&gr.length?'<option value="-">ohne Gruppe</option>':'');
  $('dgFilter').value=RDGRP; $('dgFilter').style.display=gr.length?'':'none';
  $('dgInfo').textContent=RD.diagramme.length?RD.diagramme.length+' Diagramm'+(RD.diagramme.length>1?'e':'')+(gr.length?' · '+gr.length+' Gruppe'+(gr.length>1?'n':''):''):'';
  if(!RD.diagramme.length){ $('dgBox').innerHTML=`<div class="panel" style="margin-top:14px"><div class="dgleer">Noch keine Diagramme.<br>
    <b>⇪ Konfiguration hochladen</b> übernimmt Diagramme, Gruppen und virtuelle Topics aus der config.json des <b>MQTT-Dashboard-MK4</b><br>(dort Einstellungen → Konfiguration sichern → herunterladen) – oder mit <b>+ Diagramm</b> selbst anlegen.</div></div>`; return; }
  const teile=[]; const gruppen=[...gr.map(g=>({g,D:RD.diagramme.filter(d=>d.gruppe===g.id)})),{g:null,D:RD.diagramme.filter(d=>!d.gruppe)}].filter(x=>x.D.length);
  for(const {g,D} of gruppen){
    if(RDGRP&&(RDGRP==='-'?g:(!g||g.id!==RDGRP))) continue;
    const kopf=gr.length?`<div class="dggh"><i style="background:${g?g.farbe:'#5d6b77'}"></i>${esc(g?g.name:'ohne Gruppe')}<span>${D.length}</span></div>`:'';
    teile.push(`<div class="dggrp">${kopf}<div class="dgcharts cols-${cols}">${D.map(rdKarte).join('')}</div></div>`); }
  $('dgBox').innerHTML=teile.join('');
  $('dgBox').querySelectorAll('.dglg span').forEach(sp=>sp.onclick=()=>{ RDAUS[sp.dataset.k]=!RDAUS[sp.dataset.k]; lsSet('ed_rd_aus',JSON.stringify(RDAUS)); sp.classList.toggle('off',!!RDAUS[sp.dataset.k]); rdZeichnen(sp.dataset.k.split('|')[0]); });
  $('dgBox').querySelectorAll('[data-ed]').forEach(b=>b.onclick=()=>rdEdit(b.dataset.ed));
  $('dgBox').querySelectorAll('[data-mv]').forEach(b=>b.onclick=()=>rdSchieben(b.dataset.id,Number(b.dataset.mv)));
  $('dgBox').querySelectorAll('canvas').forEach(cv=>{ const id=cv.dataset.id;
    cv.onmousemove=e=>{ const r=cv.getBoundingClientRect(); RDHOV={id,x:e.clientX-r.left}; rdZeichnen(id); };
    cv.onmouseleave=()=>{ RDHOV=null; rdZeichnen(id); }; });
  rdZeichnenAlle();
}
function rdKarte(c){
  const d=RDDAT[c.id]||{serien:[]}; const eh=[...new Set(d.serien.map(s=>s.einheit).filter(Boolean))];
  return `<div class="panel dgc" id="dgc_${esc(c.id)}"><div class="ph"><b title="${esc(c.name)}">${esc(c.name)}</b>${eh.length?`<span class="bdg">${esc(eh.join(' · '))}</span>`:''}${c.zeitraum_h?`<span class="bdg">${c.zeitraum_h} h</span>`:''}${c.stufen?'<span class="bdg">Stufen</span>':''}
    <span class="r"><button data-mv="-1" data-id="${esc(c.id)}" title="nach vorn">▲</button><button data-mv="1" data-id="${esc(c.id)}" title="nach hinten">▼</button><button data-ed="${esc(c.id)}" title="bearbeiten">✎</button></span></div>
    <div class="dglg">${d.serien.map((s,j)=>{ const k=c.id+'|'+j; return `<span data-k="${esc(k)}" class="${RDAUS[k]?'off':''}${s.fehler?' err':''}" title="${esc(s.topic)}${s.virtuell?' (virtuell)':''}${s.fehler?' – '+esc(s.fehler):''}"><i style="background:${s.farbe}"></i><em>${esc(s.name)}</em><b>${s.aktuell==null?'–':rdZahl(s.aktuell)+(s.einheit?' '+esc(s.einheit):'')}</b></span>`; }).join('')}</div>
    <div class="dgbx h-${c.hoehe}"><canvas data-id="${esc(c.id)}"></canvas><div class="leer" id="dgl_${esc(c.id)}"></div></div></div>`;
}
function rdZeichnenAlle(){ if(!RD||VIEW!=='dg') return; RD.diagramme.forEach(c=>rdZeichnen(c.id)); }
function rdNice(x){ const p=Math.pow(10,Math.floor(Math.log10(x))), f=x/p; return (f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10)*p; }
function rdAchse(mn,mx,any,fMin,fMax,h){ const fa=fMin!=null, fb=fMax!=null; if(!any){ mn=0; mx=1; }
  if(mx-mn<1e-9){ mn-=1; mx+=1; } else { const pad=(mx-mn)*.08; if(!fa) mn-=pad; if(!fb) mx+=pad; }
  if(fa) mn=fMin; if(fb) mx=fMax; if(mx<=mn) mx=mn+1;
  const st=rdNice((mx-mn)/(h<200?3:5)), ticks=[]; for(let v=Math.ceil(mn/st-1e-9)*st; v<=mx+1e-9&&ticks.length<20; v+=st) ticks.push(Math.abs(v)<st*1e-9?0:v);
  return {min:mn,max:mx,ticks}; }
function rdZeichnen(id){
  const c=(RD&&RD.diagramme||[]).find(x=>x.id===id), d=RDDAT[id]; const cv=document.querySelector('#dgBox canvas[data-id="'+CSS.escape(id)+'"]');
  if(!c||!d||!cv) return; const box=cv.parentNode, W=box.clientWidth, H=box.clientHeight; if(!W||!H) return;
  const dpr=window.devicePixelRatio||1; if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){ cv.width=Math.round(W*dpr); cv.height=Math.round(H*dpr); }
  const ctx=cv.getContext('2d'); ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,W,H);
  const t1=Date.now()/1000, span=(c.zeitraum_h||RDH)*3600, t0=t1-span;
  const achsen=rdSerAchsen(c,d.serien); const S=d.serien.map((s,j)=>({s,j,ax:achsen[j],aus:!!RDAUS[c.id+'|'+j]}));
  const rng={L:{mn:Infinity,mx:-Infinity,any:false,n:0},R:{mn:Infinity,mx:-Infinity,any:false,n:0}};
  S.forEach(o=>{ rng[o.ax].n++; if(o.aus) return; const r=rng[o.ax]; o.pk=o.s.punkte.filter((p,i,a)=>p[0]>=t0||(c.stufen&&a[i+1]&&a[i+1][0]>=t0)||(c.stufen&&i===a.length-1));
    o.pk.forEach(p=>{ if(p[1]<r.mn) r.mn=p[1]; if(p[1]>r.mx) r.mx=p[1]; r.any=true; }); });
  const any=rng.L.any||rng.R.any; $('dgl_'+id).textContent=any?'':(d.serien.some(s=>s.fehler)?'Keine Daten – '+(d.serien.find(s=>s.fehler).fehler):'Keine Daten im Zeitraum – ein Punkt pro Minute, sobald MQTT-Nachrichten eintreffen');
  const hasR=rng.R.n>0; const A={L:rdAchse(rng.L.mn,rng.L.mx,rng.L.any,c.y_min,c.y_max,H)}; if(hasR) A.R=rdAchse(rng.R.mn,rng.R.mx,rng.R.any,c.y2_min,c.y2_max,H);
  const einh=ax=>[...new Set(S.filter(o=>o.ax===ax).map(o=>o.s.einheit||''))].filter(Boolean).join(' / ');
  const uL=einh('L'), uR=hasR?einh('R'):'';
  ctx.font='10.5px '+getComputedStyle(document.body).getPropertyValue('--mono'); const lw=ax=>Math.max(0,...ax.ticks.map(v=>ctx.measureText(rdZahl(v)).width));
  const L=Math.ceil(Math.max(lw(A.L),uL?ctx.measureText(uL).width-4:0))+12, R=hasR?Math.ceil(Math.max(lw(A.R),uR?ctx.measureText(uR).width-4:0))+12:10, T=(uL||uR)?18:8, B=20;
  const pw=Math.max(10,W-L-R), ph=Math.max(10,H-T-B); const X=t=>L+(t-t0)/span*pw; const mkY=a=>v=>T+(a.max-v)/(a.max-a.min)*ph; const Y={L:mkY(A.L)}; if(hasR) Y.R=mkY(A.R);
  ctx.strokeStyle='#1c252e'; ctx.lineWidth=1; ctx.fillStyle='#5d6b77'; ctx.textBaseline='middle'; ctx.textAlign='right';
  A.L.ticks.forEach(v=>{ const y=Math.round(Y.L(v))+.5; ctx.beginPath(); ctx.moveTo(L,y); ctx.lineTo(L+pw,y); ctx.stroke(); ctx.fillText(rdZahl(v),L-6,y); });
  if(hasR){ ctx.textAlign='left'; A.R.ticks.forEach(v=>{ const y=Math.round(Y.R(v))+.5; ctx.beginPath(); ctx.moveTo(L+pw,y); ctx.lineTo(L+pw+4,y); ctx.stroke(); ctx.fillText(rdZahl(v),L+pw+6,y); }); }
  if(uL||uR){ ctx.textBaseline='top'; const fL=hasR?((S.find(o=>o.ax==='L')||{}).s||{}).farbe:null, fR=hasR?((S.find(o=>o.ax==='R')||{}).s||{}).farbe:null;
    if(uL){ ctx.textAlign='left'; ctx.fillStyle=fL||'#5d6b77'; ctx.fillText(uL,2,1); } if(uR){ ctx.textAlign='right'; ctx.fillStyle=fR||'#5d6b77'; ctx.fillText(uR,W-2,1); } ctx.fillStyle='#5d6b77'; }
  const st=[300,600,900,1800,3600,7200,10800,21600,43200,86400].find(v=>span/v<=Math.max(2,Math.floor(pw/72)))||86400, tzo=new Date().getTimezoneOffset()*60;
  ctx.textAlign='center'; ctx.textBaseline='top';
  for(let t=Math.ceil((t0-tzo)/st)*st+tzo; t<=t1; t+=st){ const x=Math.round(X(t))+.5; ctx.beginPath(); ctx.moveTo(x,T); ctx.lineTo(x,T+ph); ctx.stroke(); const dt=new Date(t*1000);
    ctx.fillText(dt.getHours()===0&&dt.getMinutes()===0&&span>6*3600?dt.toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit'}):String(dt.getHours()).padStart(2,'0')+':'+String(dt.getMinutes()).padStart(2,'0'),Math.min(Math.max(x,L+14),L+pw-14),T+ph+5); }
  ctx.save(); ctx.beginPath(); ctx.rect(L,T-1,pw+1,ph+2); ctx.clip(); ctx.lineJoin='round'; ctx.lineCap='round';
  const luecke=Math.max(1800,span*.05);
  S.forEach(o=>{ if(o.aus||!o.pk||!o.pk.length) return; const YY=Y[o.ax], a=A[o.ax]; let seg=[], segs=[];
    o.pk.forEach((p,i)=>{ if(i&&!c.stufen&&p[0]-o.pk[i-1][0]>luecke){ segs.push(seg); seg=[]; } seg.push(p); }); segs.push(seg);
    segs.forEach(sg=>{ ctx.beginPath(); let fx=null, lx=null, ly=null;
      sg.forEach(p=>{ const x=X(Math.max(p[0],t0)), y=YY(p[1]); if(fx===null){ ctx.moveTo(x,y); fx=x; } else if(c.stufen){ ctx.lineTo(x,ly); ctx.lineTo(x,y); } else ctx.lineTo(x,y); lx=x; ly=y; });
      if(c.stufen){ ctx.lineTo(L+pw,ly); lx=L+pw; } if(sg.length===1&&!c.stufen) ctx.arc(lx,ly,1.6,0,Math.PI*2);
      ctx.strokeStyle=o.s.farbe; ctx.lineWidth=1.8; ctx.stroke();
      if(c.fuellen){ const base=YY(Math.max(a.min,Math.min(a.max,0>=a.min&&0<=a.max?0:a.min))); ctx.lineTo(lx,base); ctx.lineTo(fx,base); ctx.closePath(); ctx.globalAlpha=.12; ctx.fillStyle=o.s.farbe; ctx.fill(); ctx.globalAlpha=1; } }); });
  ctx.restore();
  // Tooltip
  if(RDHOV&&RDHOV.id===id&&RDHOV.x>=L&&RDHOV.x<=L+pw){ const hx=RDHOV.x, t=t0+(hx-L)/pw*span; ctx.strokeStyle='rgba(217,225,232,.35)'; ctx.beginPath(); ctx.moveTo(Math.round(hx)+.5,T); ctx.lineTo(Math.round(hx)+.5,T+ph); ctx.stroke();
    const zeilen=[]; S.forEach(o=>{ if(o.aus||!o.pk||!o.pk.length) return; let best=null;
      if(c.stufen){ for(const p of o.pk){ if(p[0]<=t) best=p; else break; } } else { let bd=Infinity; for(const p of o.pk){ const dd=Math.abs(p[0]-t); if(dd<bd){ bd=dd; best=p; } } if(bd>Math.max(600,span/60)) best=null; }
      if(!best) return; const y=Y[o.ax](best[1]); ctx.fillStyle=o.s.farbe; ctx.beginPath(); ctx.arc(c.stufen?hx:X(best[0]),y,3,0,Math.PI*2); ctx.fill();
      zeilen.push([o.s.farbe,o.s.name+': '+rdZahl(best[1])+(o.s.einheit?' '+o.s.einheit:'')]); });
    ctx.font='11px '+getComputedStyle(document.body).getPropertyValue('--mono'); ctx.textBaseline='top';
    const kopf=new Date(t*1000).toLocaleString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
    const bw=Math.max(ctx.measureText(kopf).width,...zeilen.map(z=>ctx.measureText(z[1]).width+14))+16, bh=10+15*(zeilen.length+1);
    let bx=hx+12; if(bx+bw>W-2) bx=hx-12-bw; bx=Math.max(2,bx); const by=T+2;
    ctx.fillStyle='rgba(11,14,17,.95)'; ctx.strokeStyle='#33414d'; ctx.fillRect(bx,by,bw,bh); ctx.strokeRect(bx+.5,by+.5,bw-1,bh-1);
    ctx.textAlign='left'; ctx.fillStyle='#8796a3'; ctx.fillText(kopf,bx+8,by+6);
    zeilen.forEach((z,i)=>{ ctx.fillStyle=z[0]; ctx.fillRect(bx+8,by+6+15*(i+1)+4,8,3); ctx.fillStyle='#d9e1e8'; ctx.fillText(z[1],bx+22,by+6+15*(i+1)); }); }
}
async function rdSpeichern(neu){ const j=await post('api/reiter',{reiter:neu}); if(j.ok){ await loadRd(); } return j; }
async function rdSchieben(id,dir){ if(!RD) return; const n=JSON.parse(JSON.stringify(RD)), L=n.diagramme, i=L.findIndex(d=>d.id===id); if(i<0) return;
  // innerhalb derselben Gruppe verschieben
  let k=i+dir; while(k>=0&&k<L.length&&(L[k].gruppe||null)!==(L[i].gruppe||null)) k+=dir; if(k<0||k>=L.length) return;
  [L[i],L[k]]=[L[k],L[i]]; await rdSpeichern(n); }
// --- Bearbeiten ---
function rdEdit(id){
  if(!RD) return; const c=id?RD.diagramme.find(d=>d.id===id):null;
  RDED={id:c?c.id:null, serien:c?JSON.parse(JSON.stringify(c.serien)):[{topic:'',name:'',farbe:RDFARB[0],einheit:'',achse:'auto',json_pfad:'',faktor:1}]};
  $('dgEdTitel').textContent=c?'Diagramm bearbeiten':'Neues Diagramm'; $('deDel').style.display=c?'':'none'; msg('deMsg','');
  $('de_name').value=c?c.name:''; $('de_einheit').value=c?c.einheit:''; $('de_hoehe').value=c?c.hoehe:'m'; $('de_stufen').value=c&&c.stufen?'1':'0'; $('de_fuellen').checked=!!(c&&c.fuellen);
  $('de_gruppe').innerHTML='<option value="">ohne Gruppe</option>'+RD.gruppen.map(g=>`<option value="${esc(g.id)}">${esc(g.name)}</option>`).join('');
  $('de_gruppe').value=c?(c.gruppe||''):(RDGRP&&RDGRP!=='-'?RDGRP:'');
  $('de_zeitraum').innerHTML='<option value="">wie Ansicht</option>'+RDZ.map(h=>`<option value="${h}">fest ${h} h</option>`).join(''); $('de_zeitraum').value=c&&c.zeitraum_h?String(c.zeitraum_h):'';
  for(const k of ['y_min','y_max','y2_min','y2_max']) $('de_'+k).value=c&&c[k]!=null?String(c[k]).replace('.',','):'';
  const tp=new Set(); RD.diagramme.forEach(d=>d.serien.forEach(s=>tp.add(s.topic))); RD.virtuell.forEach(v=>{ tp.add(v.name); v.quellen.forEach(q=>tp.add(q)); });
  $('deTopics').innerHTML=[...tp].sort().map(t=>`<option value="${esc(t)}">`).join('');
  rdSerZeichnen(); $('dgMod').classList.add('on'); setTimeout(()=>$('de_name').focus(),50);
}
function rdSerLesen(){ RDED.serien=[...$('deSer').querySelectorAll('tr[data-i]')].map(tr=>{ const q=c=>tr.querySelector(c);
  return {topic:q('.se-t').value.trim(),name:q('.se-n').value.trim(),einheit:q('.se-e').value.trim(),achse:q('.se-a').value,farbe:q('.se-f').value,json_pfad:q('.se-j').value.trim(),faktor:q('.se-k').value.replace(',','.')||1}; }); }
function rdSerZeichnen(){
  $('deSer').innerHTML='<tr><th>Topic</th><th style="width:15%">Bezeichnung</th><th style="width:8%">Einheit</th><th style="width:10%">Achse</th><th style="width:12%">JSON-Feld</th><th style="width:7%">Faktor</th><th style="width:52px">Farbe</th><th style="width:34px"></th></tr>'+
    RDED.serien.map((s,i)=>`<tr data-i="${i}"><td><input class="se-t" list="deTopics" value="${esc(s.topic)}" placeholder="z. B. wohnzimmer/temperatur"></td><td><input class="se-n" value="${esc(s.name)}" maxlength="60" placeholder="wie Topic"></td>
      <td><input class="se-e" value="${esc(s.einheit)}" maxlength="16" placeholder="Standard"></td><td><select class="se-a"><option value="auto">auto</option><option value="links">links</option><option value="rechts">rechts</option></select></td>
      <td><input class="se-j" value="${esc(s.json_pfad||'')}" placeholder="leer = Zahl"></td><td><input class="se-k" value="${esc(String(s.faktor??1).replace('.',','))}"></td>
      <td><input type="color" class="se-f" value="${esc(s.farbe)}"></td><td><button class="btn" data-sdel="${i}" title="entfernen">✕</button></td></tr>`).join('');
  $('deSer').querySelectorAll('tr[data-i]').forEach((tr,i)=>tr.querySelector('.se-a').value=RDED.serien[i].achse||'auto');
  $('deSer').querySelectorAll('[data-sdel]').forEach(b=>b.onclick=()=>{ rdSerLesen(); RDED.serien.splice(Number(b.dataset.sdel),1); rdSerZeichnen(); });
  $('deAdd').disabled=RDED.serien.length>=12;
}
$('deAdd').onclick=()=>{ rdSerLesen(); if(RDED.serien.length>=12) return; const used=RDED.serien.map(s=>s.farbe);
  RDED.serien.push({topic:'',name:'',farbe:RDFARB.find(f=>!used.includes(f))||RDFARB[RDED.serien.length%12],einheit:'',achse:'auto',json_pfad:'',faktor:1}); rdSerZeichnen(); };
$('dgEdX').onclick=()=>$('dgMod').classList.remove('on');
$('dgMod').onclick=e=>{ if(e.target===$('dgMod')) $('dgMod').classList.remove('on'); };
$('deSave').onclick=async()=>{ rdSerLesen(); const zahl=v=>{ v=v.trim().replace(',','.'); return v===''?null:Number(v); };
  const neu={id:RDED.id,name:$('de_name').value.trim()||'Diagramm',gruppe:$('de_gruppe').value||null,einheit:$('de_einheit').value.trim(),hoehe:$('de_hoehe').value,
    stufen:$('de_stufen').value==='1',fuellen:$('de_fuellen').checked,zeitraum_h:$('de_zeitraum').value?Number($('de_zeitraum').value):null,
    y_min:zahl($('de_y_min').value),y_max:zahl($('de_y_max').value),y2_min:zahl($('de_y2_min').value),y2_max:zahl($('de_y2_max').value),serien:RDED.serien.filter(s=>s.topic)};
  if(!neu.serien.length){ msg('deMsg','Bitte mindestens ein Topic eintragen.','err'); return; }
  const n=JSON.parse(JSON.stringify(RD)); const i=n.diagramme.findIndex(d=>d.id===RDED.id); if(i>=0) n.diagramme[i]=neu; else n.diagramme.push(neu);
  msg('deMsg','speichere …'); const j=await rdSpeichern(n); if(j.ok){ $('dgMod').classList.remove('on'); } else msg('deMsg',j.fehler||'Fehler','err'); };
$('deDel').onclick=async()=>{ if(!RDED.id||!confirm('Diagramm wirklich löschen?')) return; const n=JSON.parse(JSON.stringify(RD)); n.diagramme=n.diagramme.filter(d=>d.id!==RDED.id);
  const j=await rdSpeichern(n); if(j.ok) $('dgMod').classList.remove('on'); else msg('deMsg',j.fehler||'Fehler','err'); };
$('dgNeu').onclick=()=>rdEdit(null);
$('dgRng').onclick=e=>{ const b=e.target.closest('button'); if(!b) return; RDH=Number(b.dataset.h); lsSet('ed_rd_h',RDH); loadRd(); };
$('dgSp').onclick=e=>{ const b=e.target.closest('button'); if(!b) return; RDCOLS=Number(b.dataset.c); lsSet('ed_rd_cols',RDCOLS); rdBauen(); };
$('dgFilter').onchange=()=>{ RDGRP=$('dgFilter').value; lsSet('ed_rd_grp',RDGRP); rdBauen(); };
window.addEventListener('resize',()=>{ if(VIEW==='dg') rdZeichnenAlle(); });
// --- Hochladen (MK4-Konfiguration) ---
let RDDATEI=null;
async function rdDateiLesen(file){ const txt=(await file.text()).replace(/^﻿/,''); return JSON.parse(txt); }
function rdZaehlen(j){ if(j&&j.reiter) j=j.reiter; if(Array.isArray(j&&j.diagramme)) return {d:j.diagramme.length,g:(j.gruppen||[]).length,v:(j.virtuell||[]).length,w:0};
  if(Array.isArray(j&&j.charts)) return {d:j.charts.length,g:(j.groups||[]).length,v:(j.virtual_topics||[]).length,w:(j.widgets||[]).length};
  const it=(j&&(j.items||j.widgets))||[]; return {d:it.filter(x=>x&&x.type==='chart').length,g:it.filter(x=>x&&x.type==='group').length,v:it.filter(x=>x&&x.type==='virtual').length,w:it.filter(x=>x&&['button','slider','display'].includes(x.type)).length}; }
$('dgUp').onclick=()=>$('dgFile').click();
$('dgFile').onchange=async()=>{ const f=$('dgFile').files[0]; $('dgFile').value=''; if(!f) return;
  try{ RDDATEI=await rdDateiLesen(f); }catch(e){ RDDATEI=null; alert(f.name+': keine gültige JSON-Datei'); return; }
  const z=rdZaehlen(RDDATEI); msg('dgImpMsg','');
  $('dgImpTxt').innerHTML=`Datei <b>${esc(f.name)}</b>: ${z.d} Diagramm${z.d===1?'':'e'}, ${z.g} Gruppe${z.g===1?'':'n'}, ${z.v} virtuelle${z.v===1?'s':''} Topic${z.v===1?'':'s'}${z.w?` · ${z.w} Schalter/Slider/Anzeigen werden nicht übernommen`:''}.<br>
    Bisher: ${RD?RD.diagramme.length:0} Diagramme. <b>Ersetzen</b> tauscht alle Diagramme, Gruppen und virtuellen Topics aus, <b>Anhängen</b> fügt sie hinzu.`;
  $('dgImp').classList.add('on'); };
$('dgImp').querySelectorAll('[data-m]').forEach(b=>b.onclick=async()=>{ const m=b.dataset.m; if(!m){ $('dgImp').classList.remove('on'); return; }
  msg('dgImpMsg','übernehme …'); const j=await post('api/reiter/import',{datei:RDDATEI,modus:m});
  if(!j.ok){ msg('dgImpMsg',j.fehler||'Fehler','err'); return; } $('dgImp').classList.remove('on'); RDGRP=''; lsSet('ed_rd_grp','');
  await loadRd(); loadCfg(); toastRd(j.text+(j.hinweise&&j.hinweise.length?' · Hinweise: '+j.hinweise.join(' · '):'')); });
function toastRd(t){ $('dgInfo').textContent=t; setTimeout(()=>{ if(RD) $('dgInfo').textContent=RD.diagramme.length+' Diagramme'; },9000); }
// --- Einstellungen → Diagramme → Reiter Diagramme ---
let RDCFG=null;
function rdSetBuild(){ if(!CFG||!CFG.energie.reiter) return; RDCFG=JSON.parse(JSON.stringify(CFG.energie.reiter));
  $('rd_standard_h').innerHTML=RDZ.map(h=>`<option value="${h}">${h} h</option>`).join(''); $('rd_standard_h').value=String(RDCFG.standard_h); $('rd_spalten').value=String(RDCFG.spalten);
  rdGrZeichnen(); rdVtZeichnen(); }
function rdGrLesen(){ RDCFG.gruppen=[...$('rdGr').querySelectorAll('tr[data-i]')].map((tr,i)=>({id:RDCFG.gruppen[i].id,name:tr.querySelector('.g-n').value.trim(),farbe:tr.querySelector('.g-f').value})); }
function rdGrZeichnen(){ const anz=id=>RDCFG.diagramme.filter(d=>d.gruppe===id).length;
  $('rdGr').innerHTML=RDCFG.gruppen.length?'<tr><th>Name</th><th style="width:60px">Farbe</th><th style="width:120px">Diagramme</th><th style="width:40px"></th></tr>'+RDCFG.gruppen.map((g,i)=>`<tr data-i="${i}"><td><input class="g-n" value="${esc(g.name)}" maxlength="60"></td><td><input type="color" class="g-f" value="${esc(g.farbe)}"></td><td class="small">${anz(g.id)}</td><td><button class="btn" data-gdel="${i}">✕</button></td></tr>`).join(''):'<tr><td class="small">keine Gruppen</td></tr>';
  $('rdGr').querySelectorAll('[data-gdel]').forEach(b=>b.onclick=()=>{ rdGrLesen(); const g=RDCFG.gruppen.splice(Number(b.dataset.gdel),1)[0]; RDCFG.diagramme.forEach(d=>{ if(d.gruppe===g.id) d.gruppe=null; }); rdGrZeichnen(); }); }
$('rdGrAdd').onclick=()=>{ rdGrLesen(); let n=1; while(RDCFG.gruppen.some(g=>g.id==='grp'+n)) n++; RDCFG.gruppen.push({id:'grp'+n,name:'Gruppe '+n,farbe:RDFARB[RDCFG.gruppen.length%12]}); rdGrZeichnen(); };
function rdVtLesen(){ RDCFG.virtuell=[...$('rdVt').querySelectorAll('tr[data-i]')].map((tr,i)=>({id:RDCFG.virtuell[i].id,name:tr.querySelector('.v-n').value.trim(),quellen:tr.querySelector('.v-q').value.split(/[,;\n]/).map(x=>x.trim()).filter(Boolean),formel:tr.querySelector('.v-f').value.trim(),einheit:tr.querySelector('.v-e').value.trim()})); }
function rdVtZeichnen(){
  $('rdVt').innerHTML=RDCFG.virtuell.length?'<tr><th style="width:24%">Name (Topic)</th><th>Quell-Topics (a, b, c … durch Komma getrennt)</th><th style="width:18%">Formel</th><th style="width:8%">Einheit</th><th style="width:40px"></th></tr>'+RDCFG.virtuell.map((v,i)=>`<tr data-i="${i}"><td><input class="v-n" value="${esc(v.name)}"></td><td><input class="v-q" value="${esc(v.quellen.join(', '))}"></td><td><input class="v-f" value="${esc(v.formel)}"></td><td><input class="v-e" value="${esc(v.einheit)}"></td><td><button class="btn" data-vdel="${i}">✕</button></td></tr>`).join(''):'<tr><td class="small">keine virtuellen Topics</td></tr>';
  $('rdVt').querySelectorAll('[data-vdel]').forEach(b=>b.onclick=()=>{ rdVtLesen(); RDCFG.virtuell.splice(Number(b.dataset.vdel),1); rdVtZeichnen(); }); }
$('rdVtAdd').onclick=()=>{ rdVtLesen(); let n=1; while(RDCFG.virtuell.some(v=>v.id==='vt'+n)) n++; RDCFG.virtuell.push({id:'vt'+n,name:'virtual/topic'+n,quellen:[],formel:'a',einheit:''}); rdVtZeichnen(); };
$('rdSave').onclick=async()=>{ rdGrLesen(); rdVtLesen(); RDCFG.standard_h=Number($('rd_standard_h').value); RDCFG.spalten=Number($('rd_spalten').value);
  msg('rdSaveMsg','speichere …'); const j=await post('api/reiter',{reiter:RDCFG}); if(j.ok){ msg('rdSaveMsg','gespeichert','ok'); RDH=0; lsSet('ed_rd_h',''); RDCOLS=0; lsSet('ed_rd_cols',''); loadCfg(); loadRd(); } else msg('rdSaveMsg',j.fehler||'Fehler','err'); };
$('rdUp').onclick=async()=>{ const f=$('rdFile').files[0]; if(!f){ msg('rdMsg','Bitte zuerst eine Datei auswählen.','err'); return; }
  let d; try{ d=await rdDateiLesen(f); }catch(e){ msg('rdMsg',f.name+': keine gültige JSON-Datei','err'); return; }
  msg('rdMsg','übernehme …'); const j=await post('api/reiter/import',{datei:d,modus:$('rdModus').value});
  if(!j.ok){ msg('rdMsg',j.fehler||'Fehler','err'); return; } msg('rdMsg',j.text+(j.hinweise&&j.hinweise.length?' · Hinweise: '+j.hinweise.join(' · '):''),'ok'); $('rdFile').value=''; loadCfg(); loadRd(); };

// ---------- Einstellungen ----------
async function post(url,body){ const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); return r.json(); }
function msg(id,t,cls){ const e=$(id); e.textContent=t; e.className='msg '+(cls||''); }
const FIELDS={mq:['aktiv','host','port','benutzer','passwort','client_id'],web:['port','titel'],sy:['standby_verhindern']};
const SEC={mq:'mqtt',web:'web',sy:'system'};
const EMF=['senden','basis_topic','intervall_s','erzwingen_s','retain','nur_aenderungen','json_topic'];
async function loadCfg(){
  if(cfgOffen()) return;                 // nicht überschreiben, während jemand tippt
  try{ const r=await fetch('api/config',{cache:'no-store'}); const j=await r.json(); CFG=j.config; CINFO=j; }catch(e){ return; }
  for(const p in FIELDS) for(const k of FIELDS[p]){ const el=$('c_'+p+'_'+k), v=CFG[SEC[p]][k]; if(el.type==='checkbox') el.checked=!!v; else el.value=k==='passwort'?'':(v??''); }
  for(const k of EMF){ const el=$('c_em_'+k), v=CFG.energie.mqtt[k]; if(el.type==='checkbox') el.checked=!!v; else el.value=v??''; }
  $('pwHint').textContent=CFG.mqtt.passwort_gesetzt?'Passwort gesetzt · leer lassen = unverändert':'kein Passwort';
  $('cfgPath').textContent=CINFO.datei; $('impPinBox').style.display=CINFO.solar_pin?'block':'none';
  msBuild(); tBuild(); dgBuild(); rdSetBuild();
}
function cfgOffen(){ const a=document.activeElement; return !!a&&a.closest&&!!a.closest('#v-set')&&['INPUT','SELECT','TEXTAREA'].includes(a.tagName); }
function collect(){ const out={}; for(const p in FIELDS){ out[SEC[p]]={}; for(const k of FIELDS[p]){ const el=$('c_'+p+'_'+k);
    out[SEC[p]][k]=el.type==='checkbox'?el.checked:el.type==='number'?(el.value===''?null:Number(el.value)):el.value.trim(); } }
  out.energie={mqtt:{}}; for(const k of EMF){ const el=$('c_em_'+k); out.energie.mqtt[k]=el.type==='checkbox'?el.checked:el.type==='number'?(el.value===''?null:Number(el.value)):el.value.trim(); }
  if(!out.mqtt.passwort) delete out.mqtt.passwort; return out; }
function msgS(t,c){ document.querySelectorAll('.msgSave').forEach(e=>{ e.textContent=t; e.className='msg msgSave '+(c||''); }); }
document.querySelectorAll('.sv').forEach(b=>b.onclick=async()=>{ msgS('speichere …');
  try{ const j=await post('api/config',collect()); if(!j.ok){ msgS(j.fehler||'Fehler','err'); return; } msgS('Gespeichert.','ok');
    if(j.neuer_port&&j.neuer_port!=location.port){ msgS('Gespeichert – wechsle auf Port '+j.neuer_port+' …','ok'); setTimeout(()=>{location.href=location.protocol+'//'+location.hostname+':'+j.neuer_port+'/#set/allg';},1500); }
    else { loadCfg(); poll(); } }catch(e){ msgS('Fehler: '+e,'err'); } });
$('btnTestMq').onclick=async()=>{ msg('msgMq','teste …'); try{ const j=await post('api/test_mqtt',collect().mqtt); msg('msgMq',j.ok?'Verbindung zum Broker OK':'Fehlgeschlagen: '+j.fehler,j.ok?'ok':'err'); }catch(e){ msg('msgMq','Fehler: '+e,'err'); } };
async function loadLog(){ try{ const r=await fetch('api/log',{cache:'no-store'}); const j=await r.json(); const el=$('log'); const unten=el.scrollTop+el.clientHeight>=el.scrollHeight-20;
  el.textContent=j.zeilen.join('\n')||'—'; if(unten) el.scrollTop=el.scrollHeight; }catch(e){} }
// MQTT-Auswahl
let MQ=null, MQX=new Set(), mqT=null;
async function loadAuswahl(){ try{ const r=await fetch('api/mqtt/auswahl',{cache:'no-store'}); MQ=await r.json(); MQX=new Set(MQ.ausgeschlossen); renderAuswahl(); }catch(e){} }
function renderAuswahl(){ if(!MQ) return; const f=$('mqFilter').value.trim().toLowerCase(); const base=MQ.basis_topic;
  const rows=MQ.werte.filter(w=>!f||w[0].toLowerCase().includes(f));
  $('mqTab').innerHTML='<tr><th style="width:34px"></th><th>Topic</th><th>Wert</th></tr>'+rows.map(w=>`<tr class="${MQX.has(w[0])?'mqoff':''}"><td><input type="checkbox" class="mqcb" data-t="${esc(w[0])}" ${MQX.has(w[0])?'':'checked'}></td><td class="l"><span class="topic">${esc(base)}/${esc(w[0])}</span></td><td>${esc(w[1]==null?'–':typeof w[1]==='number'?nf(w[1],Math.abs(w[1])<10&&w[1]%1?2:0):w[1])}</td></tr>`).join('');
  $('mqZahl').textContent=(MQ.werte.length-MQX.size)+' von '+MQ.werte.length+' werden gesendet';
  document.querySelectorAll('#mqTab .mqcb').forEach(cb=>cb.onchange=()=>{ cb.checked?MQX.delete(cb.dataset.t):MQX.add(cb.dataset.t); cb.closest('tr').classList.toggle('mqoff',!cb.checked); mqSave(); }); }
function mqSave(){ clearTimeout(mqT); msg('mqMsg','…'); mqT=setTimeout(async()=>{ try{ const j=await post('api/mqtt/auswahl',{ausgeschlossen:[...MQX]}); msg('mqMsg',j.ok?'gespeichert':j.fehler,j.ok?'ok':'err'); if(j.ok) $('mqZahl').textContent=(MQ.werte.length-MQX.size)+' von '+MQ.werte.length+' werden gesendet'; }catch(e){ msg('mqMsg','Fehler','err'); } },500); }
$('mqFilter').oninput=renderAuswahl;
$('mqAlle').onclick=()=>{ if(!MQ) return; const f=$('mqFilter').value.trim().toLowerCase(); MQ.werte.forEach(w=>{ if(!f||w[0].toLowerCase().includes(f)) MQX.delete(w[0]); }); renderAuswahl(); mqSave(); };
$('mqKeine').onclick=()=>{ if(!MQ) return; const f=$('mqFilter').value.trim().toLowerCase(); MQ.werte.forEach(w=>{ if(!f||w[0].toLowerCase().includes(f)) MQX.add(w[0]); }); renderAuswahl(); mqSave(); };
// Import
$('impGo').onclick=async()=>{ const jobs=[['wp',$('impWp').files[0]],['solar',$('impSo').files[0]]].filter(x=>x[1]); if(!jobs.length){ msg('impMsg','Bitte eine config.json auswählen','err'); return; }
  const texte=[]; for(const [art,file] of jobs){ try{ const cfg=JSON.parse(await file.text()); const j=await post('api/import',{art,config:cfg,pin:$('impPin').value});
      texte.push(j.ok?j.text:(art==='wp'?'Wärmepumpe':'Solar')+': '+j.fehler); if(!j.ok){ msg('impMsg',texte.join(' · '),'err'); return; } }catch(e){ msg('impMsg',file.name+': keine gültige JSON-Datei','err'); return; } }
  msg('impMsg',texte.join(' · '),'ok'); $('impPin').value=''; $('impWp').value=''; $('impSo').value=''; loadCfg(); poll(); };

// ---------- Messstellen ----------
let lastTopic=null;
document.addEventListener('focusin',e=>{ if(e.target&&e.target.dataset&&e.target.dataset.topic) lastTopic=e.target; });
function inp(id,v,ph,topic,typ){ return `<input type="${typ||'text'}" id="${id}" value="${esc(v??'')}" placeholder="${esc(ph||'')}"${topic?' data-topic="1"':''}${typ==='number'?' step="any"':''}>`; }
function freiBelegt(m,info){ return !!(m.aktiv||m.topic||(m.name&&m.name!==info[0])); }
function msZahl(){
  document.querySelectorAll('.msp').forEach(p=>{ const k=[...p.querySelectorAll('.ms')].filter(x=>x.style.display!=='none');
    const z=p.querySelector('[data-mszahl]'); if(z) z.textContent=k.filter(x=>!x.classList.contains('off')).length+' von '+k.length+' aktiv'; });
  const l=$('msFreiLeer'); if(l) l.style.display=FREI.some(id=>$('ms_'+id)&&$('ms_'+id).style.display!=='none')?'none':''; }
function msBuild(){
  if(!CFG) return; const E=CFG.energie, I=CINFO.messstellen_info; const BER={};
  for(const id of CINFO.reihenfolge){ const m=E.messstellen[id], info=I[id], art=info[1];
    let f=`<div class="f span2"><label>${art==='temp'?'Topic Temperatur (°C)':'Topic Leistung (W)'}</label>${inp('m_'+id+'_topic',m.topic,art==='zaehler'?'/Keller/Schaltschrank/Z1/power':art==='temp'?'shellyplus1-heizraum/temperature:100':'shellypro3em-…/Power',1)}</div>
      <div class="f"><label>JSON-Feld</label>${inp('m_'+id+'_json_pfad',m.json_pfad,'leer = reine Zahl')}</div>
      <div class="f"><label>Faktor</label>${inp('m_'+id+'_faktor',m.faktor,'1',0,'number')}</div>`;
    if(art==='zaehler'){ f+=`<div class="f"><label>Rolle</label><select id="m_${id}_rolle">${Object.entries(CINFO.rollen).map(([k,v])=>`<option value="${k}" ${m.rolle===k?'selected':''}>${esc(v)}</option>`).join('')}</select></div>
      <div class="f span2"><label>Topic Zählerstand Bezug (kWh)</label>${inp('m_'+id+'_bezug_topic',m.bezug_topic,'…/e_in',1)}</div>
      <div class="f"><label>JSON-Feld Bezug</label>${inp('m_'+id+'_bezug_pfad',m.bezug_pfad,'')}</div>
      <div class="f span2"><label>Topic Zählerstand Einspeisung (kWh)</label>${inp('m_'+id+'_einsp_topic',m.einsp_topic,'…/e_out',1)}</div>
      <div class="f"><label>JSON-Feld Einspeisung</label>${inp('m_'+id+'_einsp_pfad',m.einsp_pfad,'')}</div>
      <div class="f"><label>Faktor Zählerstände</label>${inp('m_'+id+'_zaehler_faktor',m.zaehler_faktor,'1',0,'number')}<div class="h">Wh → 0.001</div></div>`; }
    if(art==='unter'&&'teil_von' in m){ const st=m.teil_von||m.zweig||'haus';
      f+=`<div class="f span2"><label>Strang im Anlagenschema</label><select class="sel2" id="m_${id}_strang" data-id="${id}">${[['haus','an der Hausverteilung (Vertrag Haushalt)'],['wp','am WP-Zähler, parallel zur Wärmepumpe (Vertrag Wärmepumpe)'],['wohnung1','in '+E.messstellen.wohnung1.name+' (hinter deren Zähler)'],['wohnung2','in '+E.messstellen.wohnung2.name+' (hinter deren Zähler)'],
        ['haushalt','im '+((E.schema||{}).rest_name||'Allgemeinstrom')+' (Teil des Rests, Vertrag Haushalt)']].map(([k,v])=>`<option value="${k}" ${st===k?'selected':''}>${esc(v)}</option>`).join('')}</select><div class="h">in einer Wohnung: wird vom Wohnungszähler abgezogen, Vertrag wie die Wohnung · im ${esc((E.schema||{}).rest_name||'Allgemeinstrom')}: steht im Schema hinter dem Rest-Knoten</div>
        <input type="hidden" id="m_${id}_zweig" value="${esc(m.zweig||'haus')}"><input type="hidden" id="m_${id}_teil_von" value="${esc(m.teil_von||'')}"></div>`; }
    else if(art==='unter'){ f+=`<div class="f span2"><label>Zweig / Vertrag</label><select id="m_${id}_zweig">${Object.entries(CINFO.zweige).map(([k,v])=>`<option value="${k}" ${m.zweig===k?'selected':''}>${esc(v)}</option>`).join('')}</select>${'teil_von' in m?'<div class="h">gilt nur, wenn das Gerät nicht in einer Wohnung hängt</div>':''}</div>`;
      if(false) f+=`<div class="f"><label>Hängt in</label><select id="m_${id}_teil_von">${[['','direkt (eigener Abgang)'],['wohnung1',E.messstellen.wohnung1.name],['wohnung2',E.messstellen.wohnung2.name]].map(([k,v])=>`<option value="${k}" ${(m.teil_von||'')===k?'selected':''}>${k?'Wohnung: ':''}${esc(v)}</option>`).join('')}</select><div class="h">hinter dem Unterzähler der Wohnung → wird dort abgezogen</div></div>`; }
    if(art==='temp') f+=`<div class="f"><label>Korrektur (K)</label>${inp('m_'+id+'_offset',m.offset,'0',0,'number')}<div class="h">Anlegefühler messen oft etwas zu niedrig</div></div>`;
    if('gruppe' in m) f+=`<div class="f"><label>Gruppe</label><input type="text" id="m_${id}_gruppe" value="${esc(m.gruppe||'')}" maxlength="30" list="grListe" placeholder="z. B. Wohnung EG"><div class="h">für die Monatsauswertung je Gruppe (Reiter Kosten)</div></div>`;
    const frei=FREI.includes(id), belegt=!frei||freiBelegt(m,info);
    const ber=art==='temp'?'temp':frei?'frei':(id==='wohnung1'||id==='wohnung2')?'wohn':art==='unter'?'geraet':'grund';
    (BER[ber]=BER[ber]||[]).push(`<div class="ms ${m.aktiv?'':'off'}" id="ms_${id}" style="${belegt?'':'display:none'}"><div class="hd"><label class="chk" style="margin:0"><input type="checkbox" id="m_${id}_aktiv" ${m.aktiv?'checked':''}> aktiv</label>
      <input type="text" id="m_${id}_name" value="${esc(m.name)}" maxlength="40"><span class="ds">${esc(info[2])}</span>${frei?`<button class="btn" data-freidel="${id}" style="margin-left:6px">entfernen</button>`:''}<div class="live" id="live_${id}">–</div></div>
      <div class="form">${f}</div></div>`); }
  const grn=[...new Set(CINFO.reihenfolge.map(id=>E.messstellen[id].gruppe).filter(Boolean))].sort();
  const BTXT=[
    ['grund','#f5a524','Zähler &amp; Hauptmessstellen','Amtliche Zähler Z1/Z2 (Messkonzept 8) und Shellys an Wärmepumpe und Wechselrichter – Grundlage des Energieflusses.'],
    ['wohn','#60a5fa','Wohnungen','Unterzähler der Wohnungen. Geräte und eigene Messstellen können einer Wohnung zugeordnet werden und werden dann von deren Zähler abgezogen.'],
    ['geraet','#34d399','Verbraucher &amp; Geräte','Ladepunkte, Klimaanlagen, Waschmaschinen, Trockner und E-Fahrräder. Strang im Anlagenschema und Gruppe je Gerät wählbar.'],
    ['frei','#a78bfa','Eigene Messstellen','Frei hinzufügen, benennen und einem Strang im Anlagenschema zuweisen (Hausverteilung, WP-Zähler, Wohnung oder Allgemeinstrom).'],
    ['temp','#22d3ee','Rohrtemperaturen','Anlegefühler an den Leitungen der Wärmepumpe. Die Werte erscheinen im Reiter Heizung → Anlage direkt an den Rohren.']];
  const out=BTXT.map(([k,c,t,d],i)=>`<div class="panel msp" style="--msc:${c}"><div class="ph"><b><span class="nr">${i+1}</span>${t}</b><span class="r">${k==='frei'?'<button class="btn" id="msFreiAdd">+ Messstelle hinzufügen</button>':`<span class="small" data-mszahl="${k}"></span>`}</span></div><div class="pb"><div class="msd">${d}</div>${(BER[k]||[]).join('')||'<div class="leer">keine</div>'}${k==='frei'?'<div class="leer" id="msFreiLeer">Noch keine eigenen Messstellen – oben rechts hinzufügen.</div>':''}</div></div>`);
  $('msListe').innerHTML=out.join('')+`<datalist id="grListe">${grn.map(g=>`<option value="${esc(g)}">`).join('')}</datalist>`;
  for(const id of CINFO.reihenfolge) $('m_'+id+'_aktiv').onchange=e=>{ $('ms_'+id).classList.toggle('off',!e.target.checked); msZahl(); };
  msZahl();
  // Strang-Auswahl -> Zweig + „hängt in“
  document.querySelectorAll('select[id$="_strang"]').forEach(sel=>sel.onchange=()=>{ const id=sel.dataset.id, v=sel.value;
    $('m_'+id+'_teil_von').value=(v.startsWith('wohnung')||v==='haushalt')?v:''; $('m_'+id+'_zweig').value=v==='wp'?'wp':'haus'; });
  const fa=$('msFreiAdd'); if(fa){ const frei=()=>FREI.find(id=>$('ms_'+id).style.display==='none');
    fa.disabled=!frei(); fa.onclick=()=>{ const id=frei(); if(!id) return; const k=$('ms_'+id); k.style.display=''; $('m_'+id+'_aktiv').checked=true; k.classList.remove('off');
      $('m_'+id+'_name').select(); k.scrollIntoView({behavior:'smooth',block:'center'}); fa.disabled=!frei(); msZahl(); }; }
  document.querySelectorAll('[data-freidel]').forEach(b=>b.onclick=()=>{ const id=b.dataset.freidel; const I=CINFO.messstellen_info[id];
    $('m_'+id+'_aktiv').checked=false; $('m_'+id+'_name').value=I[0]; $('m_'+id+'_topic').value=''; $('m_'+id+'_json_pfad').value=''; $('m_'+id+'_faktor').value=1;
    if($('m_'+id+'_gruppe')) $('m_'+id+'_gruppe').value=''; $('m_'+id+'_strang').value='haus'; $('m_'+id+'_strang').onchange();
    $('ms_'+id).style.display='none'; if($('msFreiAdd')) $('msFreiAdd').disabled=false; msZahl(); msg('msMsg','Messstelle entfernt – zum Übernehmen speichern.'); });
  $('ms_alter').value=E.max_alter_s; $('ms_netzq').value=E.netz_quelle||'huawei'; const SC=E.schema||{}; $('ms_schema').value=SC.unter_hinter_haushalt?'1':'0'; $('ms_rest').value=SC.rest_name||'Allgemeinstrom'; $('hz_aktiv').checked=E.heizung.aktiv; $('hz_basis').value=E.heizung.basis_topic; hzRegBuild();
  $('msBroker').textContent='Broker: '+(CFG.mqtt.host?CFG.mqtt.host+':'+CFG.mqtt.port:'keiner eingetragen');
  hzNamenBuild(); msLive();
}
let HZR=null;
function hzRegBuild(){ if(!CFG) return; const R=CFG.energie.heizung.regler||[];
  HZR=R.length?JSON.parse(JSON.stringify(R)):[{name:'',topic:'',wohnung:'wohnung1'},{name:'',topic:'',wohnung:'wohnung2'}]; hzRegZeichnen(); }
function hzRegZeichnen(){
  const st='width:100%;background:var(--bg2);border:1px solid var(--line2);padding:6px 8px;font-family:var(--mono);font-size:12.5px;color:var(--txt);outline:none';
  $('hzRegTab').innerHTML='<tr><th style="width:22%">Name</th><th>Topic des Reglers</th><th style="width:22%">gehört zu</th><th style="width:40px"></th></tr>'+HZR.map((r,i)=>`<tr data-i="${i}">
      <td><input type="text" class="hzr-n" value="${esc(r.name||'')}" placeholder="z. B. Fußbodenheizung EG" maxlength="40" style="${st}"></td>
      <td><input type="text" class="hzr-t" data-topic="1" value="${esc(r.topic||'')}" placeholder="homematic/…/fussbodenheizung" style="${st}"></td>
      <td><select class="sel2 hzr-w">${[['','keiner Wohnung'],['wohnung1',sName('wohnung1')],['wohnung2',sName('wohnung2')]].map(([v,l])=>`<option value="${v}" ${(r.wohnung||'')===v?'selected':''}>${esc(l)}</option>`).join('')}</select></td>
      <td><button class="btn" data-hzrdel="${i}" title="Regler entfernen">✕</button></td></tr>`).join('');
  $('hzRegTab').querySelectorAll('[data-hzrdel]').forEach(b=>b.onclick=()=>{ hzRegLesen(); HZR.splice(Number(b.dataset.hzrdel),1); hzRegZeichnen(); });
  $('hzRegAdd').disabled=HZR.length>=8; }
function hzRegLesen(){ HZR=[...$('hzRegTab').querySelectorAll('tr[data-i]')].map(tr=>({name:tr.querySelector('.hzr-n').value.trim(),topic:tr.querySelector('.hzr-t').value.trim(),wohnung:tr.querySelector('.hzr-w').value})); }
$('hzRegAdd').onclick=()=>{ hzRegLesen(); HZR.push({name:'',topic:'',wohnung:''}); hzRegZeichnen(); };
function hzNamenBuild(){ if(!CFG||!D) return; const N=CFG.energie.heizung.namen||{}; const WO=CFG.energie.heizung.wohnung||{}; const AUS=new Set(CFG.energie.heizung.aus||[]); const H=D.heizung||[];
  const eigen=(CFG.energie.heizung.regler||[]).length>0;
  if(!H.length){ $('hzNamen').innerHTML=`<div class="empty">${eigen?'Von den eingetragenen Topics kam noch keine Nachricht.':'Noch keine Aktoren mit Ventilen empfangen. Läuft die HmIP-MQTT-Bridge und stimmt das Basis-Topic?'} MQTT muss verbunden sein.</div>`; return; }
  $('hzNamen').innerHTML=H.map(g=>`<div class="ms" style="margin-top:10px"><div class="hd"><label class="chk" style="margin:0"><input type="checkbox" class="hza" data-t="${esc(g.topic)}" ${AUS.has(g.topic)?'':'checked'}> anzeigen</label>
      ${eigen?`<b style="font-weight:500">${esc(g.name)}</b><span class="small">${g.wohnung?'· '+esc(sName(g.wohnung)):''}</span>`:`<input type="text" class="hzn" data-k="${esc(g.topic)}" value="${esc(N[g.topic]||'')}" placeholder="${esc(g.name_auto)}" maxlength="40">
      <select class="hzw" data-t="${esc(g.topic)}" style="width:auto">${[['','keiner Wohnung zugeordnet'],['wohnung1',sName('wohnung1')],['wohnung2',sName('wohnung2')]].map(([v,l])=>`<option value="${v}" ${(WO[g.topic]||'')===v?'selected':''}>${v?'gehört zu ':''}${esc(l)}</option>`).join('')}</select>`}
      <span class="ds">${esc(g.modell||'Fußbodenheizungsaktor')}${g.raum?' · Raum '+esc(g.raum):''} · <span class="topic">${esc(g.topic)}</span></span><div class="live">${g.wartet?'wartet auf Daten':g.zonen.length+' Zonen'}</div></div>
    <table class="vbt"><tr><th style="width:30%">Zone (Bridge)</th><th>eigener Name</th><th style="width:90px">Ventil</th></tr>${g.zonen.map(x=>`<tr><td>${esc(x.auto)}</td><td><input type="text" class="hzn" data-k="${esc(x.key)}" value="${esc(N[x.key]||'')}" placeholder="${esc(x.auto)}" maxlength="40"></td><td>${x.ventil==null?'–':nf(x.ventil)+' %'}</td></tr>`).join('')}</table></div>`).join(''); }
function msLive(){ if(!D||!CINFO) return; const S=D.messstellen||{}; const ZN={ok:['ok','ok'],aus:['aus',''],fehlt:['kein Topic','warn'],wartet:['wartet auf Werte','warn'],alt:['veraltet','err'],fehler:['Fehler','err']};
  for(const id of CINFO.reihenfolge){ const el=$('live_'+id); if(!el) continue; const s=S[id]; if(!s){ el.textContent='–'; continue; }
    const w=s.werte[id]||{}; const z=ZN[s.zustand]||[s.zustand,''];
    const istT=CINFO.messstellen_info[id]&&CINFO.messstellen_info[id][1]==='temp';
    let t=`<span class="badge ${z[1]}">${esc(z[0])}</span> ${w.v!=null?esc(istT?nf(w.v,1)+' °C':pws(w.v)):''}`;
    const sub=[]; if(w.alter!=null) sub.push('vor '+nf(w.alter)+' s'); if(w.fehler) sub.push(w.fehler); if(w.roh&&w.fehler) sub.push('„'+w.roh+'“');
    const b=s.werte[id+':bezug'], e=s.werte[id+':einsp']; if(b&&b.v!=null) sub.push('Bezug '+nf(b.v,3)+' kWh'); if(e&&e.v!=null) sub.push('Einsp. '+nf(e.v,3)+' kWh');
    if(id==='solar'&&w.v!=null&&D.fluss&&D.fluss.werte.wr!=null&&D.fluss.werte.wr>300&&w.v<-150) sub.push('Vorzeichen? Faktor -1');
    el.innerHTML=t+(sub.length?'<small>'+esc(sub.join(' · '))+'</small>':''); }
  if(!$('hzNamen').querySelector('input')) hzNamenBuild(); }
function msCollect(){ const E=CFG.energie; const out={}; for(const id of CINFO.reihenfolge){ const m=JSON.parse(JSON.stringify(E.messstellen[id]));
    for(const k of Object.keys(m)){ const el=$('m_'+id+'_'+k); if(!el) continue; m[k]=el.type==='checkbox'?el.checked:el.type==='number'?(el.value===''?null:Number(el.value)):el.value.trim(); } out[id]=m; }
  const namen={}; document.querySelectorAll('.hzn').forEach(i=>{ if(i.value.trim()) namen[i.dataset.k]=i.value.trim(); });
  for(const k in (E.heizung.namen||{})) if(!(k in namen)&&!document.querySelector('.hzn[data-k="'+CSS.escape(k)+'"]')) namen[k]=E.heizung.namen[k];
  const aus=new Set(E.heizung.aus||[]); document.querySelectorAll('.hza').forEach(c=>{ c.checked?aus.delete(c.dataset.t):aus.add(c.dataset.t); });
  const wohnung=Object.assign({},E.heizung.wohnung||{}); document.querySelectorAll('.hzw').forEach(x=>{ if(x.value) wohnung[x.dataset.t]=x.value; else delete wohnung[x.dataset.t]; });
  hzRegLesen();
  return {messstellen:out,heizung:{aktiv:$('hz_aktiv').checked,basis_topic:$('hz_basis').value.trim(),namen,aus:[...aus],wohnung,regler:HZR.filter(r=>r.topic)},max_alter_s:Number($('ms_alter').value),netz_quelle:$('ms_netzq').value,schema:{unter_hinter_haushalt:$('ms_schema').value==='1',rest_name:$('ms_rest').value.trim()||'Allgemeinstrom'}}; }
$('msSave').onclick=async()=>{ if(!CFG) return; msg('msMsg','speichere …'); try{ const j=await post('api/messstellen',msCollect()); if(!j.ok){ msg('msMsg',j.fehler,'err'); return; } msg('msMsg','Gespeichert – Messstellen werden neu abonniert.','ok'); await loadCfg(); poll(); loadMonate(); }catch(e){ msg('msMsg','Fehler: '+e,'err'); } };
$('tsGo').onclick=async()=>{ msg('tsMsg','suche … (6 s)'); $('tsGo').disabled=true;
  try{ const j=await post('api/topics_suchen',{sekunden:6,filter:$('tsFilter').value.trim()}); if(!j.ok){ msg('tsMsg',j.fehler,'err'); return; }
    msg('tsMsg',j.topics.length+' Topics'+(j.voll?' (Liste voll – Filter nutzen)':''),'ok');
    $('tsTab').innerHTML='<tr><th>Topic</th><th style="text-align:left">letzter Wert</th><th>Anz.</th></tr>'+j.topics.map(t=>`<tr data-t="${esc(t.topic)}"><td class="l"><span class="topic">${esc(t.topic)}</span></td><td class="w" title="${esc(t.wert)}">${esc(t.wert)}</td><td>${t.n}</td></tr>`).join('');
    document.querySelectorAll('#tsTab tr[data-t]').forEach(tr=>tr.onclick=()=>{ if(!lastTopic){ msg('tsMsg','Erst in ein Topic-Feld klicken, dann auf das Topic.','err'); return; } lastTopic.value=tr.dataset.t; lastTopic.focus(); msg('tsMsg','übernommen: '+tr.dataset.t+' – bitte speichern','ok'); });
  }catch(e){ msg('tsMsg','Fehler: '+e,'err'); } finally{ $('tsGo').disabled=false; } };

// ---------- Eigene Diagramme ----------
let DG=[]; const DGF=['#facc15','#2dd4bf','#f97316','#a78bfa','#3b82f6','#f472b6'];
function dgBuild(){ if(!CFG) return; DG=JSON.parse(JSON.stringify(CFG.energie.diagramme||[])); dgZeichnen(); }
function dgZeichnen(){
  const inp=(cls,v,ph,w)=>`<input type="text" class="${cls}" value="${esc(v??'')}" placeholder="${esc(ph||'')}" style="width:${w||'100%'};background:var(--bg2);border:1px solid var(--line2);padding:6px 8px;font-family:var(--mono);font-size:12.5px;color:var(--txt);outline:none">`;
  $('dgListe').innerHTML=DG.length?DG.map((d,i)=>`<div class="ms" data-i="${i}" style="margin-top:12px"><div class="form" style="grid-template-columns:2fr 1fr 1fr auto;align-items:end">
      <div class="f"><label>Titel</label>${inp('dg-titel',d.titel,'z. B. Pufferspeicher')}</div>
      <div class="f"><label>Reiter</label><select class="sel2 dg-ber"><option value="solar" ${d.bereich==='solar'?'selected':''}>Solar</option><option value="heizung" ${d.bereich==='heizung'?'selected':''}>Heizung</option></select></div>
      <div class="f"><label>Einheit (Standard)</label>${inp('dg-einh',d.einheit,'°C, W, %')}</div>
      <div class="f"><button class="btn" data-dgdel="${i}">Diagramm entfernen</button></div></div>
    <table class="vbt" style="margin-top:8px"><tr><th style="width:18%">Name</th><th>Topic</th><th style="width:14%">JSON-Feld</th><th style="width:90px">Faktor</th><th style="width:80px">Einheit</th><th style="width:60px">Farbe</th><th style="width:40px"></th></tr>
      ${(d.serien||[]).map((x,j)=>`<tr data-j="${j}"><td>${inp('dg-sn',x.name,'Name')}</td><td>${inp('dg-st',x.topic,'shelly…/temperature')}</td><td>${inp('dg-sp',x.json_pfad,'leer = Zahl')}</td>
        <td><input type="number" step="any" class="dg-sf" value="${x.faktor??1}" style="width:80px"></td><td>${inp('dg-se',x.einheit,d.einheit||'wie Diagramm','70px')}</td><td><input type="color" class="dg-sc" value="${x.farbe||DGF[j%6]}" style="width:44px;height:28px;background:none;border:1px solid var(--line2)"></td>
        <td><button class="btn" data-dgsdel="${i}:${j}" title="Linie entfernen">✕</button></td></tr>`).join('')}</table>
    <div class="acts" style="margin-top:8px"><button class="btn" data-dgsadd="${i}" ${(d.serien||[]).length>=6?'disabled':''}>+ Linie</button></div></div>`).join('')
    :'<div class="empty" style="margin-top:10px">Noch keine eigenen Diagramme.</div>';
  $('dgListe').querySelectorAll('[data-dgdel]').forEach(b=>b.onclick=()=>{ dgLesen(); DG.splice(Number(b.dataset.dgdel),1); dgZeichnen(); });
  $('dgListe').querySelectorAll('[data-dgsadd]').forEach(b=>b.onclick=()=>{ dgLesen(); const d=DG[Number(b.dataset.dgsadd)]; d.serien=d.serien||[]; d.serien.push({name:'',topic:'',json_pfad:'',faktor:1,farbe:DGF[d.serien.length%6]}); dgZeichnen(); });
  $('dgListe').querySelectorAll('[data-dgsdel]').forEach(b=>b.onclick=()=>{ dgLesen(); const [i,j]=b.dataset.dgsdel.split(':').map(Number); DG[i].serien.splice(j,1); dgZeichnen(); });
  $('dgAdd').disabled=DG.length>=12; }
function dgLesen(){ DG=[...$('dgListe').querySelectorAll('.ms[data-i]')].map(el=>{ const alt=DG[Number(el.dataset.i)]||{};
    return {id:alt.id||'',titel:el.querySelector('.dg-titel').value.trim(),bereich:el.querySelector('.dg-ber').value,einheit:el.querySelector('.dg-einh').value.trim(),
      serien:[...el.querySelectorAll('tr[data-j]')].map(tr=>({name:tr.querySelector('.dg-sn').value.trim(),topic:tr.querySelector('.dg-st').value.trim(),json_pfad:tr.querySelector('.dg-sp').value.trim(),
        faktor:Number(tr.querySelector('.dg-sf').value||1),einheit:tr.querySelector('.dg-se').value.trim(),farbe:tr.querySelector('.dg-sc').value}))}; }); }
$('dgAdd').onclick=()=>{ dgLesen(); DG.push({id:'',titel:'',bereich:'heizung',einheit:'°C',serien:[{name:'',topic:'',json_pfad:'',faktor:1,farbe:DGF[0]}]}); dgZeichnen(); };
$('dgSave').onclick=async()=>{ if(!CFG) return; dgLesen(); const leer=DG.some(d=>!(d.serien||[]).some(x=>x.topic));
  msg('dgMsg','speichere …'); try{ const j=await post('api/diagramme',{diagramme:DG}); if(!j.ok){ msg('dgMsg',j.fehler,'err'); return; }
    msg('dgMsg','Gespeichert – Topics werden abonniert.'+(leer?' Hinweis: Linien ohne Topic werden nicht gespeichert.':''),'ok'); await loadCfg(); frames(); }catch(e){ msg('dgMsg','Fehler: '+e,'err'); } };

// ---------- Verträge ----------
const TF=[['name','Name des Anbieters / Vertrags','text'],['art','Preisart','sel'],['aufschlag_ct','Aufschlag netto (ct/kWh)','number'],['mwst_pct','MwSt (%)','number'],
  ['fest_ct','Fester Preis / Ersatzpreis brutto (ct/kWh)','number'],['grundpreis_eur_monat','Grundpreis (€/Monat)','number'],['mqtt_topic','MQTT-Topic Preis (ct/kWh)','text'],['mqtt_pfad','JSON-Feld','text'],['mqtt_faktor','Faktor (€/kWh → 100)','number'],['laedt_speicher','lädt den Speicher (Anbieter-Steuerung)','chk']];
function tBuild(){ if(!CFG) return; const T=CFG.energie.tarife; const out=[];
  for(const [t,c,titel] of [['haus','#60a5fa','Vertrag Haushalt · Zähler Haushalt / Speicher'],['wp','#f472b6','Vertrag Wärmepumpe · WP-Zähler (Kaskade)']]){
    const rows=TF.filter(f=>!(t==='wp'&&f[0]==='laedt_speicher')).map(([k,l,typ])=>{ const v=T[t][k]; let ctl;
      if(typ==='sel') ctl=`<select class="sel" id="t_${t}_${k}">${Object.entries(CINFO.arten).map(([a,n])=>`<option value="${a}" ${v===a?'selected':''}>${esc(n)}</option>`).join('')}</select>`;
      else if(typ==='chk') ctl=`<input type="checkbox" class="mqcb" id="t_${t}_${k}" ${v?'checked':''}>`;
      else ctl=`<input type="${typ}" id="t_${t}_${k}" value="${esc(v??'')}" ${typ==='number'?'step="any" style="width:110px"':'style="width:230px;background:var(--bg2);border:1px solid var(--line2);padding:6px 8px;font-family:var(--mono);font-size:12.5px;color:var(--txt);outline:none"'}${k==='mqtt_topic'?' data-topic="1"':''}>`;
      return `<div class="row" data-k="${k}"><div class="rl">${esc(l)}</div><div class="rc">${ctl}</div></div>`; }).join('');
    const bt=`<div class="row" data-k="bestandteile"><div class="rl">Preisbestandteile vom Preisblatt eintragen (brutto oder netto, mit Stichtag)</div><div class="rc"><input type="checkbox" class="mqcb" id="t_${t}_bestandteile" ${T[t].bestandteile?'checked':''}></div></div>
      <div id="tPer_${t}"></div><div class="acts" id="tPerAdd_${t}" style="margin-top:4px"><button class="btn" data-add="${t}">+ Zeitraum (neuer Stichtag)</button><span class="small" id="tPerHint_${t}"></span></div>`;
    out.push(`<div><div class="ph" style="padding-left:0"><b style="color:${c}">● ${esc(titel)}</b></div>${rows}${bt}</div>`); }
  $('tForm').innerHTML=out.join(''); $('t_einsp').value=T.einspeisung_ct;
  TPER={haus:JSON.parse(JSON.stringify(T.haus.perioden||[])),wp:JSON.parse(JSON.stringify(T.wp.perioden||[]))};
  for(const t of ['haus','wp']){ tPerZeichnen(t); $('t_'+t+'_bestandteile').onchange=()=>tSicht(t); document.querySelector(`[data-add="${t}"]`).onclick=()=>{ tPerLesen(t);
      const letzte=TPER[t][TPER[t].length-1]; const neu=letzte?JSON.parse(JSON.stringify(letzte)):tPerLeer();
      if(letzte){ const d=new Date(); neu.ab=(d.getFullYear()+1)+'-01-01'; if(TPER[t].some(p=>p.ab===neu.ab)) neu.ab=''; }
      TPER[t].push(neu); tPerZeichnen(t); }; }
  for(const t of ['haus','wp']){ const sel=$('t_'+t+'_art'); const vis=()=>{ const a=sel.value; document.querySelectorAll(`#tForm [id^="t_${t}_"]`).forEach(el=>{ const k=el.id.slice(3+t.length); const row=el.closest('.row');
      if(k==='aufschlag_ct') row.style.display=a==='dynamisch'?'':'none'; if(k==='mwst_pct') row.style.display=(a==='dynamisch'||$('t_'+t+'_bestandteile').checked)?'':'none'; if(['mqtt_topic','mqtt_pfad','mqtt_faktor'].includes(k)) row.style.display=a==='mqtt'?'':'none'; }); tSicht(t); }; sel.onchange=vis; vis(); } }
// Preisbestandteile je Zeitraum (Stichtag „gültig ab“), Werte brutto oder netto wie auf dem Preisblatt des Anbieters
const T_ABS=[['Steuern, Abgaben und Umlagen',[['stromsteuer','Stromsteuer'],['konzession','Konzessionsabgabe'],['kwkg','KWKG-Umlage'],['stromnev','Aufschlag für besondere Netznutzung (§ 19 StromNEV)'],['offshore','Offshore-Netzumlage']],[]],
  ['Netzentgelte, Messstellenbetrieb',[['netzentgelt','Netzentgelt – Verbrauchspreis']],[['netz','Netzentgelt – Grundpreis'],['mess','Messentgelte']]],
  ['Versorgeranteil (Anbieter)',[['beschaffung','Versorgeranteil – Verbrauchspreis'],['sonstiges','Sonstiges / weiterer Aufschlag']],[['anbieter','Versorgeranteil – Grundpreis']]]];
let TPER={haus:[],wp:[]};
const tPerLeer=()=>({ab:'',angabe:'brutto',modus:'einzeln',arbeit:{},anbieter_eur_monat:0,netz_eur_monat:0,netz_eur_jahr:0,mess_eur_monat:0,mess_eur_jahr:0,arbeit_summe_ct:0,grund_summe_eur_monat:0});
function tSicht(t){ const an=$('t_'+t+'_bestandteile').checked, art=$('t_'+t+'_art').value;
  $('tPer_'+t).style.display=an?'':'none'; $('tPerAdd_'+t).style.display=an?'':'none';
  for(const k of ['aufschlag_ct','grundpreis_eur_monat']){ const r=$('t_'+t+'_'+k); if(r) r.closest('.row').style.display=an?'none':(k==='aufschlag_ct'&&art!=='dynamisch'?'none':''); }
  const mw=$('t_'+t+'_mwst_pct'); if(mw) mw.closest('.row').style.display=(an||art==='dynamisch')?'':'none';
  $('tPerHint_'+t).textContent=an&&art!=='dynamisch'?'Hinweis: Bei dieser Preisart zählen nur die Grundpreise; der Arbeitspreis bleibt wie eingestellt.':'';
  if(an&&!TPER[t].length){ TPER[t].push(tPerLeer()); tPerZeichnen(t); } }
function tGrund(p,k){ if(k==='anbieter') return [Number(p.anbieter_eur_monat||0),'monat'];
  const m=Number(p[k+'_eur_monat']||0), j=Number(p[k+'_eur_jahr']||0); return j&&!m?[j,'jahr']:[m+j/12,'monat']; }
function tPerZeichnen(t){
  const mw=Number(($('t_'+t+'_mwst_pct')||{}).value||19), f=1+mw/100;
  $('tPer_'+t).innerHTML=TPER[t].map((p,i)=>{ const netto=p.angabe==='netto', summe=p.modus==='summe';
    const sa=summe?Number(p.arbeit_summe_ct||0):Object.values(p.arbeit||{}).reduce((a,v)=>a+Number(v||0),0);
    const gm=summe?Number(p.grund_summe_eur_monat||0):Number(p.anbieter_eur_monat||0)+Number(p.netz_eur_monat||0)+Number(p.mess_eur_monat||0)+(Number(p.netz_eur_jahr||0)+Number(p.mess_eur_jahr||0))/12;
    const ab=netto?sa*f:sa, gb=netto?gm*f:gm, ang=netto?'netto':'brutto';
    const zeile=(lbl,einh,inp)=>`<div class="row"><div class="rl">${lbl} <span class="small">${einh}</span></div><div class="rc">${inp}</div></div>`;
    let felder;
    if(summe) felder=`<div class="tpg">Summen laut Preisblatt (${ang})</div>`+zeile('Verbrauchspreis gesamt','ct/kWh · ohne Börsenpreis',`<input type="number" step="any" class="tp-s" data-k="arbeit_summe_ct" value="${p.arbeit_summe_ct??0}">`)
      +zeile('Grundpreis gesamt','€/Monat',`<input type="number" step="any" class="tp-s" data-k="grund_summe_eur_monat" value="${p.grund_summe_eur_monat??0}">`);
    else felder=T_ABS.map(([titel,arb,grd])=>`<div class="tpg">${titel}</div>`
      +arb.map(([k,n])=>zeile(n,'ct/kWh',`<input type="number" step="any" class="tp-a" data-k="${k}" value="${(p.arbeit||{})[k]??0}">`)).join('')
      +grd.map(([k,n])=>{ const [v,je]=tGrund(p,k); return zeile(n,'',`<input type="number" step="any" class="tp-g" data-k="${k}" value="${Math.round(v*10000)/10000}">`
          +(k==='anbieter'?'<span class="small" style="margin-left:6px">€/Monat</span>':`<select class="tp-je" data-k="${k}" style="margin-left:6px"><option value="monat" ${je==='monat'?'selected':''}>€/Monat</option><option value="jahr" ${je==='jahr'?'selected':''}>€/Jahr</option></select>`)); }).join('')).join('');
    return `<div class="tper" data-i="${i}"><div class="tph"><b>Zeitraum ${i+1}</b> gültig ab <input type="date" class="tp-ab" value="${esc(p.ab||'')}"><span class="small">${p.ab?'':'leer = von Anfang an'}</span>
      <select class="tp-ang"><option value="brutto" ${netto?'':'selected'}>Werte brutto</option><option value="netto" ${netto?'selected':''}>Werte netto (zzgl. ${nf(mw,0)} % MwSt)</option></select>
      <select class="tp-mod"><option value="einzeln" ${summe?'':'selected'}>einzelne Bestandteile</option><option value="summe" ${summe?'selected':''}>nur Summen</option></select>
      <button class="btn" data-del="${i}" style="margin-left:auto">entfernen</button></div>${felder}
      <div class="tp-sum">Verbrauchspreis ${netto?nf(sa,3)+' ct netto = ':''}${nf(ab,2)} ct/kWh brutto · Grundpreis ${netto?nf(gm,3)+' € netto = ':''}${nf(gb,2)} €/Monat brutto<br>Arbeitspreis (dynamisch) = Börsenpreis × ${nf(f,2)} + ${nf(ab,2)} ct</div></div>`; }).join('');
  $('tPer_'+t).querySelectorAll('[data-del]').forEach(b=>b.onclick=()=>{ tPerLesen(t); TPER[t].splice(Number(b.dataset.del),1); tPerZeichnen(t); });
  $('tPer_'+t).querySelectorAll('input,select').forEach(el=>el.onchange=()=>{ tPerLesen(t); tPerZeichnen(t); }); }
function tPerLesen(t){ TPER[t]=[...$('tPer_'+t).querySelectorAll('.tper')].map((d,i)=>{ const alt=TPER[t][i]||tPerLeer();
    const p=Object.assign(tPerLeer(),JSON.parse(JSON.stringify(alt)),{ab:d.querySelector('.tp-ab').value||'',angabe:d.querySelector('.tp-ang').value,modus:d.querySelector('.tp-mod').value});
    d.querySelectorAll('.tp-s').forEach(x=>p[x.dataset.k]=Number(x.value||0));
    if(d.querySelector('.tp-a')){ p.arbeit={}; d.querySelectorAll('.tp-a').forEach(x=>p.arbeit[x.dataset.k]=Number(x.value||0)); }
    d.querySelectorAll('.tp-g').forEach(x=>{ const k=x.dataset.k, v=Number(x.value||0); if(k==='anbieter'){ p.anbieter_eur_monat=v; return; }
      const je=(d.querySelector(`.tp-je[data-k="${k}"]`)||{}).value||'monat'; p[k+'_eur_monat']=je==='monat'?v:0; p[k+'_eur_jahr']=je==='jahr'?v:0; });
    return p; }); }
$('tSave').onclick=async()=>{ if(!CFG) return; const T=JSON.parse(JSON.stringify(CFG.energie.tarife));
  for(const t of ['haus','wp']) for(const [k,,typ] of TF){ const el=$('t_'+t+'_'+k); if(!el) continue; T[t][k]=typ==='chk'?el.checked:typ==='number'?(el.value===''?null:Number(el.value)):el.value.trim(); }
  T.einspeisung_ct=Number($('t_einsp').value);
  for(const t of ['haus','wp']){ T[t].bestandteile=$('t_'+t+'_bestandteile').checked; tPerLesen(t); T[t].perioden=TPER[t]; }
  msg('tMsg','speichere …'); try{ const j=await post('api/tarife',{tarife:T}); if(!j.ok){ msg('tMsg',j.fehler,'err'); return; } msg('tMsg','Gespeichert.','ok'); await loadCfg(); poll(); loadPreise(); }catch(e){ msg('tMsg','Fehler: '+e,'err'); } };

// ---------- Start ----------
fromHash(); poll(); loadVerlauf();
setInterval(poll,3000);
setInterval(()=>{ if(VIEW==='ov') loadVerlauf(); if(VIEW==='ko'){ loadBilanz(); loadTage(); loadKosten(); } },60000);
setInterval(()=>{ if(VIEW==='ko') loadPreise(); },300000);
setInterval(()=>{ if(VIEW==='dg'&&!$('dgMod').classList.contains('on')) loadRd(); },30000);
setInterval(()=>{ if(VIEW==='set'&&SSEC==='log') loadLog(); },5000);
window.addEventListener('resize',()=>{ if(VIEW==='ov') drawVerlauf(); if(VIEW==='ko'){ drawTage(); drawPreise(); drawMonate(); drawGruppen(); } });
</script>
</body>
</html>
""".replace("/*__CSS__*/", _CSS)
