import React,{useEffect,useState} from 'react'
import {Text,View,ScrollView,Pressable,StyleSheet} from 'react-native'

import floors from './floors.json'

export function Floor({offline=false,light=false}){
  const s=light?lightStyles:styles
  const [chosen,choose]=useState(null)
  const request=React.useRef(0)
  const [result,show]=useState(null)
  const [step,next]=useState(0)
  const guide=[
    'Quédate quieto con el teléfono en la mano. El apoyo breve sobre una base nivelada independiente es opcional.',
    'Orienta +X a la derecha y +Y al fondo del plano. Usa gravedad para la vertical y una marca plana de tamaño conocido si falta escala validada.',
    'Barre lentamente el piso desde varias posiciones. Conserva los puntos de referencia visibles.',
    'Repite el barrido. Comprueba deriva y estabilidad contra un nivel y distancias independientes.'
  ]
  async function simulate(kind){
    choose(kind)
    const id=++request.current
    if(offline){show(floors[kind]);return}
    show(null)
    try{
      const response=await fetch('/api/v1',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({action:'floor',case:kind})})
      if(!response.ok)throw Error()
      const value=await response.json()
      if(id===request.current)show(value)
    }catch{if(id===request.current)show({reason:'Sin conexión'})}
  }
  return <View style={s.card}>
    <Text style={s.gold}>Nivelación en mano · Guía</Text>
    <Text style={s.copy}>{step+1}/4 · {guide[step]}</Text>
    <Pressable accessibilityRole="button" onPress={()=>next((step+1)%4)} style={s.button}>
      <Text style={s.dark}>{step===3?'Repetir guía':'Siguiente paso'}</Text>
    </Pressable>
    <Text style={s.label}>No medible · Pose, escala, visibilidad y deriva sin verificar. Se requiere recalibración.</Text>
    <Text style={s.gold}>Simulación · Tres barridos ficticios{offline?" · Sin conexión a obra":""}</Text>
    {Object.entries({level:'Nivelado',left:'Caída izquierda',right:'Caída derecha',occluded:'Oclusión',unstable:'Deriva',...(offline?{unscaled:'Sin escala verificada',tilted:'Pose desconocida',limit:'En el límite',noisy:'Ruido y valores atípicos'}:{})}).map(([key,name])=>
      <View key={key} style={{borderTopWidth:1,borderColor:light?'#ddd':'#38383c'}}>
        <Pressable accessibilityRole="button" accessibilityState={{selected:chosen===key}} onPress={()=>simulate(key)} style={{minHeight:48,justifyContent:'center'}}>
          <Text style={chosen===key?s.gold:s.copy}>{name}</Text>
        </Pressable>
    {chosen===key&&result&&<Text accessibilityLiveRegion="polite" style={[s.copy,{paddingVertical:10}]}>{result.measurable?
      'Simulación · X '+result.x_pct.toFixed(2)+' % · Y '+result.y_pct.toFixed(2)+' % · '+result.side+
      ' · Altura al origen '+result.height_m.toFixed(3)+' m · Margen de prueba ±'+result.uncertainty_pct.toFixed(2)+' pp · '+result.status:result.reason}</Text>}
      </View>)}
  </View>
}

export default function Connected(){
  const s=styles
  const [state,setState]=useState(null)
  const [error,setError]=useState(false)
  const [busy,setBusy]=useState(false)
  const sequence=React.useRef(0)
  async function read(action='read'){
    const ticket=++sequence.current
    if(action==='open')setBusy(true)
    try{
      const response=await fetch('/api/v1',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(action==='open'?{action,revision:'R3'}:{action}),
        signal:AbortSignal.timeout(5000)})
      if(!response.ok)throw Error()
      const result=await response.json()
      if(ticket===sequence.current){setError(false);setState(result)}
    }catch{
      if(ticket===sequence.current){setState(null);setError(true)}
    }finally{if(ticket===sequence.current)setBusy(false)}
  }
  useEffect(()=>{
    if(busy)return
    read()
    const timer=setInterval(()=>read(),3000)
    return ()=>clearInterval(timer)
  },[busy])
  return <ScrollView style={s.page} contentContainerStyle={s.layout}>
    <Text style={s.brand}>SENTRY    /    OBRA</Text>
    <Text style={s.label}>Prueba conectada · Solo consulta y apertura</Text>
    {state?<View style={s.layout}>
      <Text style={s.title}>EL-01 · {state.current}</Text>
      <Text style={s.copy}>Obra {state.site} · Encargado {state.manager}</Text>
      <Text style={s.label}>{state.coverage}</Text>
      {state.pauses.length===0&&<Text style={s.copy}>Sin avisos pendientes</Text>}
      {state.pauses.map(item=><View key={item.id} style={s.card}>
        <Text accessibilityRole="alert" style={s.gold}>Pausa pendiente · {item.id}</Text>
        <Text style={s.copy}>{item.reason}</Text>
        <Text style={s.label}>{item.ack?'Acuse registrado':'Pendiente de acuse'} · {item.created_utc} UTC</Text>
      </View>)}
      <Pressable disabled={busy} accessibilityRole="button" onPress={()=>read('open')} style={s.button}>
        <Text style={s.dark}>Consultar QR de prueba R3</Text>
      </Pressable>
      <Text style={s.label}>La decisión corresponde al encargado. Esta vista usa la sesión sintética del servidor local.</Text>
      <Floor/>
    </View>:<Text style={s.copy}>{error?'Sin acceso o conexión · Vigencia sin verificar':'Consultando la revisión…'}</Text>}
  </ScrollView>
}
const styles=StyleSheet.create({
  page:{flex:1,backgroundColor:'#101113'},layout:{padding:16,gap:18,width:'100%',maxWidth:660,alignSelf:'center'},
  brand:{color:'#eed1a0',letterSpacing:3,fontWeight:'700'},title:{color:'#faf8f4',fontSize:32,fontWeight:'500',letterSpacing:-1},
  copy:{color:'#f2f1ee',fontSize:17,lineHeight:25},label:{color:'#c0beba',lineHeight:21},
  gold:{color:'#f5d399',fontSize:19,fontWeight:'600'},card:{padding:18,borderRadius:20,backgroundColor:'#1d1d20',gap:10},
  button:{padding:16,borderRadius:15,backgroundColor:'#e5c18a'},dark:{color:'#161514',fontWeight:'600',textAlign:'center'}
})

const lightStyles={...styles,card:{...styles.card,backgroundColor:'#f3f3f2'},label:{...styles.label,color:'#555'},copy:{...styles.copy,color:'#202023'},gold:{...styles.gold,color:'#80551c'}}
