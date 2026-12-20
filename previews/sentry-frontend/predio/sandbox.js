'use strict';
const $=id=>document.getElementById(id), kinds={building:'Vivienda',neighbor:'Edificio vecino',tree:'Árbol',roof:'Cubierta',barrier:'Muro',pool:'Piscina'};
const fields=['x','y','z','width','length','height','angle'];
const bounds={x:[-10000,10000],y:[-10000,10000],z:[-500,10000],width:[.01,1000],length:[.01,1000],height:[.01,1000],angle:[0,359.99]};
let state={A:[],B:[]}, editing=-1, history=[];
const variant=()=>$('variant').value, say=v=>$('status').textContent=v;
const names={A:'Propuesta inicial',B:'Propuesta alternativa'};
const drawScene=sceneViewer(index=>document.querySelectorAll('.obj button:first-of-type')[index]?.click());
function checkpoint(){history.push(structuredClone(state));if(history.length>25)history.shift()}
function clearEdit(){editing=-1;$('object').reset();$('edit-title').textContent='02 · Añadir un objeto';$('save').textContent='Añadir objeto';$('clear-edit').hidden=true}
function render(){
  drawScene(state,variant(),editing);
  $('variant-name').value=names[variant()];
  for(const option of $('variant').options)option.textContent=option.value+' · '+names[option.value];
  const list=$('objects');list.replaceChildren();$('undo').disabled=!history.length;
  if(!state[variant()].length){const li=document.createElement('li');li.textContent='Aún no hay objetos en la alternativa '+variant()+'.';list.append(li)}
  for(const [i,m] of state[variant()].entries()){
   const el=document.createElement('li');el.className='obj';
   const title=document.createElement('b');title.textContent=m.label+' · '+kinds[m.kind];
   const size=document.createElement('span');size.textContent=m.width+' × '+m.length+' × '+m.height+' m · X '+m.x+' / Y '+m.y+' / Z '+m.z+' · giro '+m.angle+'°';
   const edit=document.createElement('button');edit.textContent='Editar';edit.onclick=()=>{editing=i;for(const k of ['kind','label',...fields])$(k).value=m[k];$('edit-title').textContent='02 · Editar un objeto';$('save').textContent='Guardar cambios';drawScene(state,variant(),i);$('clear-edit').hidden=false;$('label').focus()};
   const remove=document.createElement('button');remove.textContent='Quitar';remove.onclick=()=>{checkpoint();state[variant()].splice(i,1);clearEdit();render();say('Objeto quitado. Puedes deshacer el cambio.')};
   el.append(title,size,edit,remove);list.append(el)
  }
}
function valid(m){return m&&Object.hasOwn(kinds,m.kind)&&typeof m.label==='string'&&m.label.trim().length>0&&m.label.length<=60&&fields.every(k=>Number.isFinite(m[k])&&m[k]>=bounds[k][0]&&m[k]<=bounds[k][1])}
$('object').onsubmit=e=>{e.preventDefault();const o={kind:$('kind').value,label:$('label').value.trim()};for(const k of fields)o[k]=$(k).valueAsNumber;if(!valid(o))return;const arr=state[variant()];if(editing<0&&arr.length>=150){say('Máximo 150 objetos por alternativa.');return}checkpoint();if(editing<0)arr.push(o);else arr[editing]=o;clearEdit();render();say('Objeto guardado en la alternativa '+variant()+'.');$('label').focus()};
$('variant-name').onchange=()=>{names[variant()]=$('variant-name').value.trim()||variant();render()};
$('clear-edit').onclick=()=>{clearEdit();render()};$('variant').onchange=()=>{clearEdit();render()};
$('undo').onclick=()=>{if(history.length){state=history.pop();clearEdit();render();say('Último cambio de objetos deshecho.')}};
function duplicate(){const from=variant(), to=from==='A'?'B':'A';checkpoint();state[to]=structuredClone(state[from]);render();say('Objetos copiados a '+to+'.')}
$('copy').onclick=()=>{if(!state[variant()].length){say('Agrega al menos un objeto antes de copiar.');return}if(state[variant()==='A'?'B':'A'].length)$('confirm').showModal();else duplicate()};
$('copy-no').onclick=()=>$('confirm').close();$('copy-confirm').onclick=()=>{$('confirm').close();duplicate()};
$('sample').onclick=()=>{if(state.A.length||state.B.length){say('El ejemplo solo se carga en una escena vacía.');return}checkpoint();state.A=[{kind:'building',label:'Casa de muestra',x:0,y:0,z:0,width:6,length:9,height:3,angle:0},{kind:'tree',label:'Árbol de muestra',x:8,y:2,z:0,width:3,length:3,height:5,angle:0}];
 state.A.push(
  {kind:'roof',label:'Cubierta',x:0,y:0,z:3,width:6.6,length:9.6,height:.28,angle:0},
  {kind:'neighbor',label:'Vecino',x:-8,y:4,z:0,width:5,length:5,height:6,angle:0},
  {kind:'barrier',label:'Muro norte',x:0,y:8,z:0,width:10,length:.22,height:1.8,angle:0},
  {kind:'pool',label:'Piscina',x:6,y:-3,z:0,width:3,length:5,height:.12,angle:0});
 $('north').value='0';$('lat').value='-33.45';$('lon').value='-70.66';
 $('site').value='Ejemplo ficticio · Santiago';
 clearEdit();$('variant').value='A';render();say('Ejemplo ficticio cargado en A.')};
$('download').onclick=()=>{if(!$('north').checkValidity()){say('El norte debe estar entre 0 y 359,99 grados.');return}const v=serialize();
 const url=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='sentry-escena.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);say('Archivo de escena preparado.')};
$('upload').onchange=async()=>{const f=$('upload').files[0];$('upload').value='';if(!f)return;if(state.A.length||state.B.length){say('Para proteger tus cambios, abre una pestaña nueva para importar una escena.');return}
 try{if(f.size>500000)throw Error();const v=JSON.parse(await f.text());if(state.A.length||state.B.length||v.schema!=='sentry-scene-1'||v.units!=='m'||typeof v.site!=='string'||v.site.length>80||!(v.northDeg===null||Number.isFinite(v.northDeg)&&v.northDeg>=0&&v.northDeg<=359.99)||!['A','B'].every(k=>Array.isArray(v.variants?.[k])&&v.variants[k].length<=150&&v.variants[k].every(valid)))throw Error();
 if(v.names!==undefined){
   if(!['A','B'].every(key=>typeof v.names?.[key]==='string'&&v.names[key].trim()&&v.names[key].length<=45))throw Error();
   names.A=v.names.A;names.B=v.names.B;
 }
 const selected=m=>Object.fromEntries(['kind','label',...fields].map(k=>[k,m[k]]));
 checkpoint();state={A:v.variants.A.map(selected),B:v.variants.B.map(selected)};$('site').value=v.site;$('north').value=v.northDeg??'';clearEdit();render();say('Escena cargada localmente.')
 }catch{say('No se pudo abrir: formato inválido o la escena actual cambió.')}
};
function serialize(){
 return {schema:'sentry-scene-1',units:'m',northDeg:Number.isFinite($('north').valueAsNumber)?$('north').valueAsNumber:null,
  site:$('site').value.trim(),names,variants:state};
}

async function project(){
 if(location.origin!=='http://127.0.0.1:8197')return;
 const save=$('save-project');
 const api=async data=>{
   const response=await fetch('/api/v1',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
   if(!response.ok)throw Error();
   return response.json();
 };
 let record;
 try{record=await api({action:'design'})}
 catch{say('No se pudo consultar el predio.');return}
 $('inspect').hidden=false;
 if(!record.parcel||record.revision!==record.current){
   $('parcel').textContent='Norte · '+record.current+' · Vincula el CIP desde Predio para guardar en el proyecto.';
   return;
 }
 const source=record.parcel.source==='fictional'?'Muestra ficticia':'Datos transcritos';
 const describe=()=>{$('parcel').textContent=source+' · '+record.project+' · '+record.current+' · '+record.parcel.folio+' · '+record.parcel.ref+' · v'+record.version};
 describe();
 if(record.parcel.source!=='fictional')$('sample').hidden=true;
 if(record.scene && !state.A.length && !state.B.length){
   state=record.scene.variants;
   Object.assign(names,record.scene.names);
   $('site').value=record.scene.site;
   $('north').value=record.scene.northDeg??'';
   render();
 }
 save.hidden=!record.editable;
 save.onclick=async()=>{
   if(!$('north').reportValidity())return;
   save.disabled=true;
   try{
     record=await api({action:'scene',version:record.version,revision:record.current,scene:serialize()});
     describe();
     say('Escena guardada en esta sesión de prueba.');
   }catch{say('No se pudo guardar. Exporta tus cambios y comprueba la versión del predio.')}
   finally{save.disabled=false}
 };
}
render();
project();
