import React,{useEffect,useRef,useState} from 'react'
import {registerRootComponent} from 'expo'
import {View,Text,Pressable,StatusBar,BackHandler,Linking,StyleSheet,ActivityIndicator} from 'react-native'
import {SafeAreaView,SafeAreaProvider} from 'react-native-safe-area-context'
import {WebView} from 'react-native-webview'

const origin='https://sentry-estudio-obra.vercel.app'
const entry=origin+'/obra'
const nativeAR=origin+'/Costanera.usdz'
const externalAR=entry+'?panel=qr&place=1'
const source={uri:entry}

function Estudio(){
  const web=useRef(null),canGoBack=useRef(false)
  const [error,setError]=useState(false)
  const [tip,setTip]=useState('')
  useEffect(()=>{
    const sub=BackHandler.addEventListener('hardwareBackPress',()=>{
      if(!canGoBack.current||!web.current)return false
      web.current.goBack()
      return true
    })
    return ()=>sub.remove()
  },[])
  function allow({url}){
    if(url===externalAR||url===nativeAR){
      Linking.openURL(externalAR).catch(()=>setTip('Abre SENTRY en el navegador y elige RA.'))
      return false
    }
    // Keep app, redirects and subframes on the same fixed HTTPS origin.
    return url.startsWith(origin+'/')
  }
  return <SafeAreaView style={s.body}>
    <StatusBar barStyle="light-content" backgroundColor="#111113"/>
    {error?<View style={s.center}>
      <Text style={s.brand}>S E N T R Y</Text>
      <Text style={s.head}>Sin conexión al estudio</Text>
      <Text style={s.copy}>Verifica tu conexión a Internet. Las ediciones locales sin guardar se pueden perder al recargar.</Text>
      <Pressable style={s.action} onPress={()=>setError(false)}><Text style={s.actionText}>Volver a conectar</Text></Pressable>
    </View>:<WebView ref={web} source={source} style={s.body}
      applicationNameForUserAgent="SENTRYMobile/2.0"
      originWhitelist={['*']} onShouldStartLoadWithRequest={allow}
      onNavigationStateChange={state=>{canGoBack.current=state.canGoBack}}
      onOpenWindow={()=>setTip('Abre enlaces externos desde el navegador.')}
      onError={()=>setError(true)}
      onHttpError={({nativeEvent:e})=>{if(e.url===entry&&e.statusCode>=400)setError(true)}}
      onContentProcessDidTerminate={()=>setError(true)} onRenderProcessGone={()=>setError(true)}
      startInLoadingState renderLoading={()=><View style={[StyleSheet.absoluteFill,s.center]}><ActivityIndicator color="#e3c091"/></View>}
      cacheEnabled={false} sharedCookiesEnabled={false} thirdPartyCookiesEnabled={false}
      allowFileAccess={false} allowFileAccessFromFileURLs={false} allowUniversalAccessFromFileURLs={false}
      mixedContentMode="never" javaScriptCanOpenWindowsAutomatically={false}
      mediaCapturePermissionGrantType="deny" geolocationEnabled={false}
      allowsLinkPreview={false} webviewDebuggingEnabled={false}
      allowsBackForwardNavigationGestures contentInsetAdjustmentBehavior="never"
    />}
    {tip?<Pressable onPress={()=>setTip('')}><Text style={s.copy}>{tip}   ×</Text></Pressable>:null}
  </SafeAreaView>
}
function App(){return <SafeAreaProvider><Estudio/></SafeAreaProvider>}
const s=StyleSheet.create({
  body:{flex:1,backgroundColor:'#111113'},
  center:{flex:1,backgroundColor:'#111113',padding:26,justifyContent:'center',gap:15},
  brand:{color:'#e7c696',fontSize:12,fontWeight:'600'},
  head:{color:'#f5f4f3',fontSize:30,fontWeight:'600',letterSpacing:-1},
  copy:{color:'#c3c3c8',lineHeight:22,fontSize:15,paddingVertical:6},
  action:{alignSelf:'flex-start',borderRadius:10,backgroundColor:'#e7c696',padding:15},
  actionText:{color:'#1b1b1e',fontWeight:'600',fontSize:16}
})
registerRootComponent(App)
