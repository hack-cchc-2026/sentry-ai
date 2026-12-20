'use strict';
(function (host) {
  const mandatory = ['timestamp_utc','point_id','duration_s','laeq_dba'];
  const allowed = new Set([...mandatory,'activity','lafmax_dba','lcpeak_dbc']);
  function grid(s) {
    if (typeof s !== 'string' || s.length > 4e6) throw new Error('El CSV excede el tamaño permitido.');
    s=s.replace(/^\uFEFF/,'');
    const out=[];let row=[],field='',quoted=false,closed=false;
    const save=()=>{
      if(row.length>=allowed.size || field.length>256)throw new Error('Fila o campo demasiado grande.');
      row.push(field);field='';closed=false;
    };
    const line=()=>{save(); if(row.some(Boolean)) out.push(row); if(out.length>5001)throw new Error('Máximo 5.000 filas.'); row=[]};
    for(let i=0;i<s.length;i++){
      const c=s[i],n=s[i+1];
      if(quoted){ if(c==='"'){if(n==='"'){field+='"';i++}else{quoted=false;closed=true}}else{field+=c} continue; }
      if(c===','){save();continue}
      if(c==='\n'||c==='\r'){if(c==='\r'&&n==='\n')i++;line();continue}
      if(closed)throw new Error('CSV inválido: texto después de las comillas.');
      if(c==='"'){if(field)throw new Error('CSV inválido: comillas fuera de lugar.');quoted=true}else field+=c;
    }
    if(quoted) throw new Error('CSV inválido: faltan comillas de cierre.');
    line(); return out;
  }
  function range(x,label,min,max,optional=false){
    if(x===''&&optional)return null;
    if(!/^-?\d+(\.\d+)?$/.test(x??''))throw new Error(label+' no es numérico.');
    const f=Number(x); if(f<min||f>max)throw new Error(label+' fuera del rango de importación.');return f;
  }
  function parse(s){
    const a=grid(s), h=a.shift();
    if(!h||!a.length||a.length>5000)throw new Error('Se requieren entre 1 y 5.000 filas de datos.');
    if(new Set(h).size!==h.length||mandatory.some(x=>!h.includes(x))||h.some(x=>!allowed.has(x)))throw new Error('Cabecera no compatible. Usa el formato SENTRY indicado.');
    const all=a.map((row,i)=>{
      try {
        if(row.length!==h.length)throw new Error('Cantidad de columnas incorrecta.');
        const o=Object.fromEntries(h.map((k,j)=>[k,row[j].trim()]));
        if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{3})?Z$/.test(o.timestamp_utc))throw new Error('Fecha UTC inválida.');
        const at=Date.parse(o.timestamp_utc);
        if(!Number.isFinite(at)||new Date(at).toISOString()!==o.timestamp_utc.replace(/(\d\d:\d\d:\d\d)Z$/,'$1.000Z'))throw new Error('Fecha UTC inválida.');
        if(!o.point_id||o.point_id.length>80||/[\x00-\x1f\x7f]/.test(o.point_id))throw new Error('Identificador de punto inválido.');
        const activity=o.activity||'Sin registrar'; if(activity.length>120||/[\x00-\x1f\x7f]/.test(activity))throw new Error('Etiqueta de faena inválida.');
        return {at,point:o.point_id,activity,duration:range(o.duration_s,'Duración',1,86400),laeq:range(o.laeq_dba,'LAeq',0,160),max:range(o.lafmax_dba??'','LAFmax',0,160,true),peak:range(o.lcpeak_dbc??'','LCpeak',0,180,true)};
      }catch(e){throw new Error('Fila '+(i+2)+': '+e.message)}
    }).sort((x,y)=>x.at-y.at);
    const ends=new Map();
    for(const r of all){if((ends.get(r.point)??-Infinity)>r.at)throw new Error('Intervalos superpuestos para el punto «'+r.point+'».');ends.set(r.point,r.at+r.duration*1000)}
    return all;
  }
  function summarize(rows,threshold){
    if(!rows.length)return {laeq:null,max:null,peak:null,count:0,covered:0,span:0};
    if(new Set(rows.map(r=>r.point)).size!==1)throw new Error('No se combinan puntos distintos.');
    const covered=rows.reduce((a,r)=>a+r.duration,0), weighted=rows.reduce((a,r)=>a+r.duration*10**(r.laeq/10),0);
    const optionalMax=k=>rows.reduce((a,r)=>r[k]===null?a:(a===null?r[k]:Math.max(a,r[k])),null);
    return {laeq:10*Math.log10(weighted/covered),max:optionalMax('max'),peak:optionalMax('peak'),count:threshold===null?null:rows.filter(r=>r.laeq>=threshold).length,covered,span:(rows.at(-1).at-rows[0].at)/1000+rows.at(-1).duration};
  }
  // Only reviewed transports can enter the registry. A connector alone grants no capabilities.
  const meters=new Map();
  function meter(model){
    return meters.get(model)??null;
  }
  function importCSV(text,bytes){
    const rows=parse(text);
    const source=Object.freeze({version:2,transport:'csv',bytes,quality:'unverified',
      calibration:null,firmware:null,clockSync:null,series:'environment'});
    return rows.map(row=>({...row,source}));
  }
  const methods={parse,summarize,importCSV,meter};
  if(typeof module!=='undefined'&&module.exports)module.exports=methods;else host.SentryNoise=methods;
})(globalThis);
