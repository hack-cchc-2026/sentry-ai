(()=>{
 const modes=['Sistema','Claro','Oscuro'], media=matchMedia('(prefers-color-scheme: dark)')
 const key='sentry.theme'
 let mode=location.port==='8197'?'Oscuro':'Claro'
 try{const saved=localStorage.getItem(key);if(modes.includes(saved))mode=saved}catch{}
 const style=document.createElement('style')
 style.textContent=`
 #theme{position:fixed;right:max(12px,env(safe-area-inset-right));top:calc(6px + env(safe-area-inset-top));z-index:4;width:46px;min-height:46px;border-radius:50%;margin:0;padding:0;background:#272729;color:white;font-size:24px;border:1px solid #444}
 #appearance{margin:auto;max-width:min(92vw,420px);width:100%;background:#19191a;color:white;border:1px solid #444;border-radius:22px;padding:20px}
 #appearance::backdrop{background:#0007}
 #appearance button{width:auto;background:transparent;color:inherit;border:1px solid #888}
 #appearance>button{float:right;min-width:46px}
 #appearance h2{margin:12px 0}
 #appearance div{display:flex;gap:8px}
 #appearance div button{flex:1;min-width:0;font-size:14px;padding:6px 2px;border:2px solid transparent}
 #appearance button[aria-pressed=true]{border-color:#1685f8}
 #appearance i{display:block;position:relative;height:52px;margin:0 3px 8px;border-radius:8px;border:1px solid #8886;background:linear-gradient(90deg,#fff 50%,#222 50%)}
 #appearance i:before{content:'';position:absolute;inset:14% 7% 14% 24%;border-left:1px solid #9998;background:repeating-linear-gradient(0deg,transparent 0 6px,#8888 6px 8px)}
 #appearance i:after{content:'';position:absolute;right:9%;top:17%;width:38%;height:3px;background:#469eff}
 #appearance button:nth-child(2) i{background:white}
 #appearance button:nth-child(3) i{background:#222}
 @media(max-width:849px){header{padding-right:54px;min-height:58px}header:has(#counter:not([hidden])) small{display:none}}
 @media(min-width:850px){main{padding-right:66px}}
 @media(max-height:549px){main{padding-top:54px}footer{right:70px}}
 html.light body{background:white;color:#212121}
 .light header,.light nav,.light footer,.light #chat,.light #theme,.light section,.light fieldset,.light details,.light #quick,.light .shortcuts button{background:#f9f9f9;color:#212121;border-color:#e5e5e5}
 .light #appearance,.light dialog:not(#pause),.light #quick{background:white;color:#212121;border:1px solid #dedede;box-shadow:0 3px 16px #0000000d}
 .light nav button,.light header strong,.light #quick input,.light #home p,.light #site,.light #status,.light #wallValues,.light #home #status{color:#212121}
 .light #quick input::placeholder,.light header small,.light #quick small,.light #live,.light small{color:#595959}
 .light nav button[aria-current],.light nav button:hover{background:#eaeaea;color:#111}
 .light button:not(#theme):not(#chat):not(nav button):not(.shortcuts button):not(dialog button),.light #quick button{background:#212121;color:white}
 .light input:not(#quick input),.light select{border:1px solid #ccc}
 .light a,.light #wallResult,.light #message{color:#155992!important}
 .light #pause small{color:white}
 .light .mark i{background:#212121}
 `
 document.head.append(style)
 const button=document.createElement('button'),dialog=document.createElement('dialog')
 button.id='theme';button.setAttribute('aria-haspopup','dialog')
 dialog.id='appearance';dialog.setAttribute('aria-labelledby','appearanceTitle')
 dialog.innerHTML='<button aria-label="Cerrar preferencias">×</button><h2 id="appearanceTitle">Modo de color</h2><p>Elige un modo o sigue la configuración del sistema.</p><div>'+modes.map(m=>'<button><i aria-hidden="true"></i>'+m+'</button>').join('')+'</div>'
 document.body.append(button,dialog)
 const controls=[...dialog.querySelectorAll('div button')]
 function paint(){
   const dark=mode==='Oscuro'||(mode==='Sistema'&&media.matches)
   document.documentElement.classList.toggle('light',!dark)
   button.textContent=dark?'☾':'☼'
   button.setAttribute('aria-label','Modo de color · '+mode)
   controls.forEach((b,i)=>b.setAttribute('aria-pressed',String(modes[i]===mode)))
 }
 button.onclick=()=>dialog.showModal()
 dialog.querySelector('button').onclick=()=>dialog.close()
 controls.forEach((b,i)=>b.onclick=()=>{
   mode=modes[i];try{localStorage.setItem(key,mode)}catch{}
   paint();dialog.close()
 })
 media.addEventListener('change',paint);paint()
})()
