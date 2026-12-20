// Loaded only in the same-origin editor. Preserve local work while following a PC.
window.connectEstudio = ({read,follow})=>{
 const root=document.documentElement
 const host=document.querySelector('.brand')
 const state=document.createElement('span')
 host.replaceChildren(state)
 state.textContent='Estudio de volumen'
 document.addEventListener('keydown',e=>{
  if(root.classList.contains('following')&&(e.ctrlKey||e.metaKey)&&['z','y'].includes(e.key.toLowerCase()))e.stopImmediatePropagation()
 },true)
 window.studioView={
  read,
  follow(scene){
   follow(scene)
   root.classList.toggle('following',!!scene)
   state.textContent=scene?'PC · '+scene.active+' · '+scene.height.toLocaleString('es-CL')+' m':'Estudio de volumen'
  }
 }
}
