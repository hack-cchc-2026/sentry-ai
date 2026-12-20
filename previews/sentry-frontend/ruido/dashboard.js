'use strict';
const app=SentryNoise, el=id=>document.getElementById(id);
const fields = 'timestamp_utc,point_id,duration_s,laeq_dba,lafmax_dba,lcpeak_dbc,activity';
const demo = [
 '2026-12-19T12:00:00Z,Perímetro norte,60,65,69,73,Línea de base',
 '2026-12-19T12:01:00Z,Perímetro norte,60,68,72,78,Preparación',
 '2026-12-19T12:02:00Z,Perímetro norte,60,83.4,89,98,Corte de placa',
 '2026-12-19T12:03:00Z,Perímetro norte,60,85.2,91,99,Corte de placa',
 '2026-12-19T12:04:00Z,Perímetro norte,60,76.5,81,95,Barrera en revisión',
 '2026-12-19T12:06:00Z,Perímetro norte,60,71.8,75,86,Corte de prueba con barrera',
 '2026-12-19T12:07:00Z,Perímetro norte,60,69.8,74,83,Corte de prueba con barrera',
 '2026-12-19T12:00:00Z,Acceso de obra,60,70,76,,Línea de base',
 '2026-12-19T12:01:00Z,Acceso de obra,60,75,81,,Movimiento de materiales',
 '2026-12-19T12:02:00Z,Acceso de obra,60,77,83,,Movimiento de materiales'
].join('\n');
let state=[], imported=0;
const hour = new Intl.DateTimeFormat('es-CL',{timeZone:'America/Santiago',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
const full = new Intl.DateTimeFormat('es-CL',{timeZone:'America/Santiago',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
const decimal = new Intl.NumberFormat('es-CL',{minimumFractionDigits:1,maximumFractionDigits:1});
const num = n=>n===null?'—':decimal.format(n);
function note(s){el('import-status').textContent=s;el('import-status').hidden=!s}
function load(from, text, bytes){
  const next=bytes===undefined?app.parse(text):app.importCSV(text,bytes), p=el('point'), choices=[...new Set(next.map(r=>r.point))];
  state=next;p.replaceChildren(...choices.map(n=>new Option(n,n)));
  el('source').textContent=from; note('');refresh();
}
function svg(tag,a,t){
  const n=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const k in a)n.setAttribute(k,a[k]);
  if(t!==undefined)n.textContent=t;
  el('chart').append(n);
}
function chart(rows,threshold){
  const s=el('chart');s.replaceChildren();
  const shown=rows.slice(-240), l=55,r=695, t=14,b=174;
  const begin=shown[0].at, finish=shown.at(-1).at+shown.at(-1).duration*1000;
  const values=shown.map(v=>v.laeq);
  if(threshold!==null)values.push(threshold);
  const max=Math.ceil((Math.max(...values)+2)/5)*5, min=Math.floor((Math.min(...values)-2)/5)*5;
  const y=v=>b-(v-min)/(max-min)*(b-t), x=ms=>l+(ms-begin)/(finish-begin)*(r-l);
  for(let i=0;i<=4;i++){
    const val=min+(max-min)*i/4, gy=y(val);
    svg('line',{x1:l,x2:r,y1:gy,y2:gy});svg('text',{x:l-8,y:gy+4,'text-anchor':'end'},Math.round(val));
  }
  if(threshold!==null)svg('line',{x1:l,x2:r,y1:y(threshold),y2:y(threshold),class:'exceed'});
  const started=new Map();
  for(const v of shown){
    const key=v.at+1000*v.duration, pt=x(v.at+500*v.duration), yy=y(v.laeq), prior=started.get(v.at);
    if(prior)svg('path',{d:'M '+prior[0]+' '+prior[1]+' L '+pt+' '+yy,fill:'none',stroke:'#93e7ec','stroke-width':2.5});
    started.set(key,[pt,yy]);svg('circle',{cx:pt,cy:yy,r:4,fill:(threshold!==null&&v.laeq>=threshold)?'#f9c68a':'#93e7ec'});
  }
  svg('text',{x:l,y:199},hour.format(begin));svg('text',{x:r,y:199,'text-anchor':'end'},hour.format(finish));
}
function cell(tr,s,cls){const td=document.createElement('td');td.textContent=s;if(cls)td.className=cls;tr.append(td)}
function refresh(){
  const rows=state.filter(r=>r.point===el('point').value);if(!rows.length)return;
  const a=el('threshold'), limit=a.value.trim()&&a.validity.valid?Number(a.value):null;
  const agg=app.summarize(rows,limit);
  for(const [id,val] of [['laeq',agg.laeq],['max',agg.max],['peak',agg.peak]])el(id).textContent=num(val);
  el('count').textContent=agg.count===null?'—':agg.count+'/'+rows.length;
  el('coverage').textContent='Cobertura medida: '+Math.round(100*agg.covered/agg.span)+'% · '+(rows.length>240?'gráfico: últimas 240 lecturas':'sin interpolar intervalos faltantes');
  chart(rows,limit);
  const table=el('records'); table.replaceChildren();
  for(const v of rows.slice(-20).reverse()){
    const tr=document.createElement('tr'), flag=limit!==null&&v.laeq>=limit;
    for(const val of [full.format(v.at),v.duration+' s',v.activity,num(v.laeq),num(v.max),num(v.peak)])cell(tr,val);
    cell(tr,limit===null?'Sin umbral':(flag?'Revisar':'Bajo umbral'),flag?'flag':null);table.append(tr);
  }
  el('table-note').textContent='Mostrando '+Math.min(20,rows.length)+' de '+rows.length+' lecturas de '+el('point').value+'.';
}
const reset=()=>{imported++;load('Datos simulados · no son mediciones',fields+'\n'+demo)};
el('fixture').addEventListener('click',()=>{el('csv').value='';reset()});el('point').addEventListener('change',refresh);el('threshold').addEventListener('input',refresh);
el('csv').addEventListener('change',async e=>{
  const f=e.target.files[0];if(!f)return; const seq=++imported;
  try{if(f.size>4e6)throw new Error('El archivo supera 4 MB.');if(!/\.csv$/i.test(f.name))throw new Error('Usa un archivo CSV.');
    const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());if(seq===imported)load('Archivo importado · no validado como evidencia',text,f.size)}
  catch(e){if(seq===imported)note(e.message+' Se mantiene el conjunto anterior.')}
});
reset();
