'use strict';
const $ = (id) => document.getElementById(id);
const {headlines,guides,timeZone,anchorMonday} = window.SENTRY_CONTENT;
const clock = new Intl.DateTimeFormat('en-CA',{timeZone,year:'numeric',month:'2-digit',day:'2-digit'});
const day = 86400000;
function headlineIndex(instant) {
  const civil = Object.fromEntries(clock.formatToParts(instant).map(({type,value})=>[type,value]));
  const elapsed = Date.UTC(+civil.year,+civil.month-1,+civil.day) - Date.parse(anchorMonday+'T00:00:00Z');
  return Math.max(0,Math.floor(elapsed/(7*day)))%headlines.length;
}
function updateWeek() {
  const h = headlines[headlineIndex(new Date())];
  $('week').textContent=h.headline;
  $('week-link').firstChild.textContent=h.action+' ';
  $('week').onclick=$('week-link').onclick=()=>openGuide(h.guideId);
}
const guide=$('guide'), question=$('question'), nav=$('sidebar'), toggle=$('nav-toggle');
let guideOrigin=null;
function openGuide(id) {
  const g=guides[id]; if(!g) return;
  if(!guide.open) guideOrigin=document.activeElement;
  $('guide-title').textContent=g.title;
  $('steps').replaceChildren(...g.steps.map(t=>Object.assign(document.createElement('li'),{textContent:t})));
  $('limit').textContent=g.limit;
  const demo=$('demo');
  demo.hidden=!['guia-torre_a','guia-planos_dxf','guia-alertas_revision','guia-visor_3d_smartcut'].includes(id);
  demo.href='https://sentry-ai-obra.vercel.app/?plan=torre-a'+(['guia-planos_dxf','guia-alertas_revision'].includes(id)?'&rev=R3':'');
  if(!guide.open) guide.showModal();
  $('close').focus();
}
$('close').onclick=()=>guide.close();
guide.addEventListener('close',()=>{if(guideOrigin?.getClientRects().length) guideOrigin.focus(); guideOrigin=null});
document.querySelectorAll('[data-guide]').forEach(b=>b.onclick=()=>openGuide('guia-'+b.dataset.guide));
function drawer(show) {
  nav.classList.toggle('open',show);toggle.setAttribute('aria-expanded',String(show));
  toggle.setAttribute('aria-label',show?'Ocultar navegación':'Mostrar navegación');
}
toggle.onclick=()=>drawer(!nav.classList.contains('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!guide.open&&!guideOrigin&&nav.classList.contains('open')){drawer(false);toggle.focus()}});
$('new').onclick=()=>{$('conversation').replaceChildren();$('conversation').hidden=true;$('intro').hidden=false;question.value='';drawer(false);question.focus()};
$('current').onclick=()=>{drawer(false);question.focus()};
const topics=[
  ['ruido',/ruido|acustic|decibel|sonomet/],
  ['presupuesto_stock',/presupuest|costo|precio|bodega|stock|cotiz/],
  ['visor_3d_smartcut',/3d|corte|smartcut|modelo|visor/],
  ['alertas_revision',/alerta|obsolet|aviso|pausa/],
  ['muro_terreno',/muro|pared|pendiente|terreno|offset/],
  ['planos_dxf',/dxf|dwg|autocad|revision|plano|vigente/],
  ['torre_a',/torre|demo/],
  ['expo_go',/movil|telefono|android|iphone|expo/],
  ['windows_exe',/windows|exe/],
  ['publicacion',/publica|vercel|github/],
  ['asistente_documentos',/asistente|fuente|documento/],
];
function message(value,isUser,id) {
  const wrap=document.createElement('div');wrap.className='bubble'+(isUser?' user':'');wrap.textContent=value;
  if(id){
    const button=document.createElement('button');button.type='button';button.className='week-link';button.textContent='Abrir pasos y límites →';button.onclick=()=>openGuide(id);
    wrap.append(document.createElement('br'),button);
  }
  $('conversation').append(wrap);$('conversation').scrollTop=$('conversation').scrollHeight;
}
$('form').onsubmit=(e)=>{
  e.preventDefault();const q=question.value.trim();if(!q){question.value='';question.focus();return}
  const found=topics.find(([,pattern])=>pattern.test(q.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')));
  $('intro').hidden=true;$('conversation').hidden=false;
  message(q,true);
  const id=found?'guia-'+found[0]:null;
  message(id?guides[id].steps[0]:'No tengo una guía para esa consulta. Prueba con planos, alertas, visor 3D, presupuesto o ruido en obra.',false,id);
  question.value='';question.focus();
};
question.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit()}});
updateWeek();
document.addEventListener('visibilitychange',()=>{if(!document.hidden)updateWeek()});
setInterval(updateWeek,60000);

const requestedGuide = new URLSearchParams(location.search).get('guia');
if(requestedGuide && Object.hasOwn(guides,'guia-'+requestedGuide)) openGuide('guia-'+requestedGuide);
const ambientControl=$('ambient-toggle');
if(ambientControl){
  let ambient=true;
  try{ambient=localStorage.getItem('sentry.ambient')!=='off'}catch{}
  function setAmbient(show){
    ambient=show;document.documentElement.classList.toggle('ambient-static',!show);
    ambientControl.setAttribute('aria-pressed',String(show));
    ambientControl.setAttribute('aria-label',show?'Desactivar fondo animado':'Activar fondo animado');
  }
  setAmbient(ambient);
  ambientControl.onclick=()=>{setAmbient(!ambient);try{localStorage.setItem('sentry.ambient',ambient?'on':'off')}catch{}};
}
