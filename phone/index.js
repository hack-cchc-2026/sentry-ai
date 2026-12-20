import {registerRootComponent} from 'expo'
import React, {useEffect,useState} from 'react'
import {View,Text,TextInput,Pressable,ScrollView,Modal,StyleSheet,useColorScheme} from 'react-native'
import {SafeAreaProvider,SafeAreaView} from 'react-native-safe-area-context'
import {StatusBar} from 'expo-status-bar'
import AsyncStorage from '@react-native-async-storage/async-storage'
import Svg,{Path,Polygon,Line,Polyline} from 'react-native-svg'
import Connected,{Floor} from './Connected'
import samples from './samples.json'

const labels={right:'Derecha',left:'Izquierda',aligned:'Coincidente',rotated:'Girado',image:'Sin calibrar',scale:'Sin escala',old:'Revisión anterior'}
const sections=['Obra','Planos','Escanear','Hallazgos']
const key='sentry-preview-local-v1'
const mm=x=>(x>0?'+':'')+x.toFixed(1)+' mm'
const paths={
  Obra:'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
  Planos:'M3 4h18v16H3zM10 4v7H3m12 9v-6h6',
  Escanear:'M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M4 12h16',
  Hallazgos:'M12 3 2 21h20ZM12 10v4m0 3v.2',
  Nivel:'M2 12h20M5 7l14 10M12 5v2m0 10v2',
  Marca:'M12 2 21 7v10l-9 6-9-6V7ZM6 9l6-3 6 3-6 3ZM6 13l6 3 6-3M6 17l6 3 6-3',
  Enviar:'M12 20V4m-7 7 7-7 7 7',Mas:'M9 5l7 7-7 7',
  Tema:'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z'
}
function Icon({name,color,size=22}){
  return <Svg width={size} height={size} viewBox="0 0 24 24" accessible={false}>
    <Path d={paths[name]} stroke={color} strokeWidth={1.55} strokeLinecap="round" strokeLinejoin="round" fill="none"/>
  </Svg>
}
function Button({title,onPress,selected=false,compact=false,icon}){
  const s=React.useContext(Theme)
  const color=selected?s.warning.color:s.muted.color
  return <Pressable accessibilityLabel={title} accessibilityRole="button" accessibilityState={{selected}} onPress={onPress}
    style={({pressed})=>[compact?s.compact:icon?s.row:s.button,selected&&!compact&&s.active,pressed&&{opacity:0.65}]}>
    {compact&&<Icon name={title} color={color}/>}
    {icon&&<Icon name={icon} color={s.warning.color}/>}
    <Text style={[s.label,compact&&{fontSize:12,color},icon&&{flex:1,textAlign:'left'},selected&&!compact&&{color:'#1b1712'}]}>{title}</Text>
    {icon&&<Icon name="Mas" size={17} color={s.muted.color}/>}
  </Pressable>
}
function Wall({data}){
  const s=React.useContext(Theme)
  const [angle,rotate]=useState(45)
  const theta=angle*Math.PI/180
  const project=points=>points.map(([x,y,z])=>[
    160+.07*(x*Math.cos(theta)+(y-1500)*Math.sin(theta)),
    115-.061*(z-1300)-.022*(-x*Math.sin(theta)+(y-1500)*Math.cos(theta))
  ].join(',')).join(' ')
  const offset=data.corner_mm[data.worst]
  const end=160+offset*1.7
  const base=end-Math.sign(offset)*8
  return <>
    <Text style={s.body}>A {mm(data.corner_mm[0])} · B {mm(data.corner_mm[1])}</Text>
    <Svg width="100%" height={245} viewBox="0 0 320 265" accessibilityLabel="Plano translúcido y muro observado">
      <Polygon points={project(data.observed)} fill="#a3a5ae" fillOpacity={0.65} stroke="#d4d5de" strokeWidth={2}/>
      <Polygon points={project(data.approved)} fill="#e5c18a" fillOpacity={0.3} stroke="#e5c18a" strokeWidth={2} strokeDasharray="8 4"/>
      <Line x1={160} x2={160} y1={232} y2={263} stroke="#e5c18a" strokeWidth={3}/>
      {offset!==0 && <><Line x1={end} x2={end} y1={232} y2={263} stroke="#d4d5de" strokeWidth={3}/>
        <Polyline points={'160,247 '+end+',247 '+base+',241 '+end+',247 '+base+',253'} fill="none" stroke={s.body.color} strokeWidth={2}/></>}
    </Svg>
    <Text style={s.body}>Detalle ampliado · {mm(offset)} · +X hacia la derecha de A a B</Text>
    <Text style={s.muted}>Dorado discontinuo · plano aprobado. Platino · muestra observada.</Text>
    <Button title="Girar vista" onPress={()=>rotate((angle+30)%360)}/>
  </>
}
const Theme=React.createContext(null)
const modes=['Sistema','Claro','Oscuro']
function App(){
  const [mode,setMode]=useState('Oscuro')
  const [settings,toggle]=useState(false)
  const scheme=useColorScheme()
  const dark=mode==='Oscuro'||(mode==='Sistema'&&scheme==='dark')
  const s=dark?night:day
  useEffect(()=>{AsyncStorage.getItem('sentry.theme').then(v=>{if(modes.includes(v))setMode(v)}).catch(()=>{})},[])
  const [query,typeQuery]=useState('')
  const [reply,answer]=useState('')
  function lookup(){
    const term=query.trim().toLowerCase()
    answer(/^(plano|plano vigente|revisión|revision|el-01)$/.test(term)?'EL-01 · R4 vigente · Modelo de prueba':term==='evidencia'?'EL-01 · R4 · Sin evidencia real':'No tengo esa información')
  }
  const [page,setPage]=useState('Obra')
  const [sample,select]=useState('right')
  const [records,setRecords]=useState(null)
  const [warning,show]=useState(null)
  const [error,fail]=useState(false)
  useEffect(()=>{
    AsyncStorage.getItem(key).then(value=>{
      const list=JSON.parse(value||'[]')
      if(!Array.isArray(list)||!list.every(k=>k==='R3'||samples[k]?.review))throw Error()
      setRecords(list)
      if(list.length)show(list[0])
    }).catch(()=>fail(true))
  },[])
  async function pause(id){
    if(!records||error)return
    const next=[...new Set([...records,id])]
    setRecords(next)
    show(id)
    try{await AsyncStorage.setItem(key,JSON.stringify(next))}catch{fail(true)}
  }
  const data=samples[sample]
  const reason=warning==='R3'?'Plano obsoleto R3. La revisión aprobada es R4.':samples[warning]?.reason
  const paused=error||!records||records.length>0
  return <Theme.Provider value={s}><SafeAreaProvider><SafeAreaView style={s.app}>
    <StatusBar style={dark?"light":"dark"}/>
    <View style={s.header}><Icon name="Marca" color={s.warning.color} size={26}/><Text style={s.logo}>SENTRY</Text><Text style={s.muted}>Prueba local</Text>
      <Pressable accessibilityRole="button" accessibilityLabel={'Modo de color · '+mode} style={{width:46,height:46,justifyContent:'center',alignItems:'center'}} onPress={()=>toggle(!settings)}><Icon name="Tema" size={20} color={s.body.color}/></Pressable></View>
    {settings&&<View style={[s.card,{padding:12,width:"100%",maxWidth:580,alignSelf:"center"}]}><Text style={s.body}>Modo de color</Text>
      <View style={{flexDirection:'row',gap:6}}>{modes.map((m,i)=><Pressable key={m} accessibilityRole="button" accessibilityState={{selected:m===mode}} style={{flex:1,padding:4,borderWidth:2,borderRadius:12,borderColor:m===mode?'#ad8341':'transparent'}} onPress={()=>{setMode(m);toggle(false);AsyncStorage.setItem('sentry.theme',m).catch(()=>{})}}>
        <View style={{flexDirection:'row',height:40,overflow:'hidden',borderRadius:6,borderWidth:1,borderColor:'#999'}}>{[0,1].map(j=><View key={j} style={{flex:1,padding:5,backgroundColor:i===2||(!i&&j)?'#222':'white'}}><View style={{height:3,backgroundColor:'#e6bd82',marginBottom:6}}/><View style={{height:2,backgroundColor:'#999'}}/></View>)}</View>
        <Text style={[s.label,{fontSize:13}]}>{m}</Text></Pressable>)}</View></View>}
    <ScrollView key={page} keyboardShouldPersistTaps="handled" contentContainerStyle={s.content}>
      {page!=='Obra'&&<Text accessibilityRole="header" style={s.title}>{page}</Text>}
      <Text style={s.muted}>Norte  /  Pasillo  /  EL-01</Text>
      {error&&<Text style={s.warning}>Almacenamiento no disponible. Revisión sin verificar.</Text>}
      {page==='Obra'&&<>
        <Text accessibilityRole="header" style={s.title}>¿Qué revisamos hoy?</Text>
        <View style={s.card}>
          <TextInput accessibilityLabel="Consulta de obra" style={[s.body,{minHeight:48}]} placeholderTextColor={s.muted.color} placeholder="Plano vigente o evidencia" value={query} onChangeText={v=>{typeQuery(v);answer('')}} onSubmitEditing={lookup} returnKeyType="search"/>
          <View style={s.inline}>
            <Text style={[s.muted,{flex:1}]}>Consulta local</Text>
            <Pressable accessibilityRole="button" accessibilityLabel="Consultar" onPress={lookup} style={s.send}><Icon name="Enviar" color="#181616"/></Pressable>
          </View>
          {!!reply&&<Text accessibilityLiveRegion="polite" style={s.body}>{reply}</Text>}
        </View>
        <View style={s.summary}>
          <View style={s.inline}><Text style={[s.body,{flex:1}]}>Plano vigente</Text><Text style={s.warning}>R4</Text></View>
          <Text style={s.muted}>{paused?'Confirmación en pausa':'Sin confirmación de obra'}</Text>
        </View>
        <View>
          <Button icon="Planos" title="Consultar revisiones" onPress={()=>setPage('Planos')}/>
          <Button icon="Escanear" title="Comparar muro M-01" onPress={()=>setPage('Escanear')}/>
          <Button icon="Nivel" title="Nivelación en mano" onPress={()=>setPage('Nivelación')}/>
        </View>
        <Text style={s.muted}>Datos ficticios. Las revisiones se guardan en este dispositivo.</Text>
      </>}
      {page==='Nivelación'&&<><Button title="Volver a obra" onPress={()=>setPage("Obra")}/><Floor offline light={!dark}/></>}
      {page==='Planos'&&<>
        <View style={s.card}><Text style={s.kicker}>Plano vigente</Text>
          <Text style={s.body}>EL-01 · Muro M-01 · R4 vigente</Text>
          <Text style={s.muted}>La carga DXF y la aprobación solo están en el servidor local de trabajo.</Text></View>
        <Button icon="Hallazgos" title="Abrir R3 obsoleta" onPress={()=>pause('R3')}/>
      </>}
      {page==='Escanear'&&<>
        <Text style={s.warning}>Muro M-01 · Simulación sin cámara</Text>
        <ScrollView horizontal contentContainerStyle={s.choices}>
          {Object.keys(labels).map(id=><Button key={id} selected={id===sample} title={labels[id]} onPress={()=>select(id)}/>)}
        </ScrollView>
        {data.measurement?<Wall data={data.measurement}/>:<Text style={s.title}>No calculable</Text>}
        <Text style={s.body}>{data.reason}</Text>
        {data.review&&<Button selected title="Registrar revisión local" onPress={()=>pause(sample)}/>}
      </>}
      {page==='Hallazgos'&&<>
        <Text style={s.body}>{records?.length?'Pendientes en este dispositivo':'Sin avisos locales registrados'}</Text>
        {records?.map(id=><Button icon="Hallazgos" key={id} title={id==='R3'?'Plano obsoleto R3':'Muro · '+labels[id]} onPress={()=>show(id)}/>)}
        <Text style={s.muted}>La decisión corresponde al encargado. Esta vista no envía avisos ni permite autorizar trabajos.</Text>
      </>}
    </ScrollView>
    <View style={s.nav}>{sections.map(title=><Button compact key={title} title={title} selected={page===title||(page==="Nivelación"&&title==="Obra")} onPress={()=>setPage(title)}/>)}</View>
    <Modal transparent visible={!!warning} onRequestClose={()=>show(null)} animationType="none">
      <View style={s.backdrop}><ScrollView style={s.modal} contentContainerStyle={s.content} accessibilityViewIsModal>
        <Text style={[s.title,{fontSize:24,lineHeight:30}]} accessibilityRole="alert">Pausa: requiere revisión</Text>
        <Text style={s.warning}>{reason}</Text>
        <Text style={s.body}>Norte · Pasillo · EL-01 · {warning==='R3'?'R3 en uso':'M-01 · R4 en uso'} · R4 aprobada</Text>
        <Text style={s.body}>Encargada de prueba: Luz. Sin evidencia real.</Text>
        <Text style={s.muted}>La revisión sigue pendiente al cerrar. Este aviso no autoriza trabajos.</Text>
        <Button selected title="Volver sin resolver" onPress={()=>show(null)}/>
      </ScrollView></View>
    </Modal>
  </SafeAreaView></SafeAreaProvider></Theme.Provider>
}
const night=StyleSheet.create({
 app:{flex:1,backgroundColor:'#101011'},
 header:{flexDirection:'row',alignItems:'center',gap:10,width:'100%',maxWidth:660,alignSelf:'center',paddingLeft:20,paddingRight:8,paddingVertical:6,borderBottomWidth:1,borderColor:'#2d2d31'},
 logo:{flex:1,color:'#f5f3ef',fontWeight:'700',letterSpacing:2.4,fontSize:15},
 kicker:{fontWeight:'500',color:'#ebc991',fontSize:15},
 title:{color:'#f6f5f3',fontSize:32,lineHeight:39,letterSpacing:-1.1,fontWeight:'500'},
 body:{color:'#f0efec',fontSize:16,lineHeight:23},
 muted:{color:'#b6b5bd',fontSize:14,lineHeight:20},warning:{color:'#ebc991',fontSize:17,lineHeight:24,fontWeight:'500'},
 content:{width:'100%',maxWidth:660,alignSelf:'center',padding:20,gap:16},
 inline:{flexDirection:'row',alignItems:'center',gap:10},
 card:{padding:16,gap:8,backgroundColor:'#202023',borderColor:'#3c3c41',borderWidth:1,borderRadius:19},
 summary:{gap:5,paddingTop:10},
 send:{height:44,width:44,alignItems:'center',justifyContent:'center',backgroundColor:'#e8c58d',borderRadius:22},
 row:{minHeight:58,borderTopWidth:1,borderColor:'#343438',alignItems:'center',flexDirection:'row',gap:14,paddingVertical:8},
 button:{backgroundColor:'#28282b',borderRadius:12,minHeight:48,padding:12,justifyContent:'center'},
 label:{color:'#eeedf0',fontSize:16,fontWeight:'500',textAlign:'center'},active:{backgroundColor:'#e5c18a'},
 choices:{gap:8},compact:{flex:1,alignItems:'center',justifyContent:'center',gap:5,minHeight:56},
 nav:{flexDirection:'row',padding:6,borderTopWidth:1,borderColor:'#333335',maxWidth:660,width:'100%',alignSelf:'center'},
 backdrop:{flex:1,justifyContent:'center',alignItems:'center',backgroundColor:'#080809cf',padding:14},
 modal:{flexGrow:0,maxHeight:'84%',width:'100%',maxWidth:440,borderRadius:22,backgroundColor:'#1d1d20',borderWidth:1,borderColor:'#444449'}
})
const day={...night}
for(const k of ['logo','title','body','label'])day[k]={...night[k],color:'#212121'}
for(const k of ['card','button','modal','app','row','nav','header'])day[k]={...night[k],borderColor:'#dfdfe2',backgroundColor:['app','row','nav','header'].includes(k)?'#fcfcfb':'#f2f2f1'}
day.muted={...night.muted,color:'#595959'}
day.kicker=day.warning={...night.warning,color:'#804f0c'}
const integrated=typeof window!=='undefined' && window.location?.origin==='http://127.0.0.1:8197' &&
  window.location.pathname==='/mobile'
registerRootComponent(integrated?Connected:App)
