"""Incremental estimates for local fixtures. No inventory or approval writes."""
from collections import defaultdict
from datetime import date
import json
import re
from field import MEMBERS, require
import core_link

RISKS = ['Retrabajo y recuperación', 'Interferencias', 'Impacto en plazo',
         'Compras con espera y fecha de entrega']

def number(value):
    require(type(value) is int and 0 <= value <= 10**10, 'Se requiere un entero no negativo')
    return value

def day(value):
    require(isinstance(value,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',value),'Fecha inválida')
    return date.fromisoformat(value)

def code(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9._-]{1,60}',value),'Identificador inválido')
    return value

def compare(data,lots):
    require(data.get('moneda')=='CLP' and data.get('base')=='neto sin IVA','Base incompatible')
    before=number(data.get('inicial'))
    today=day(data.get('corte'))
    need=day(data.get('necesario'))
    require(today<=need,'Plazo inválido')
    rows=data.get('elementos')
    prices=data.get('precios')
    require(isinstance(rows,list) and 1<=len(rows)<=100 and isinstance(prices,dict),'Faltan elementos o precios')
    seen=set()
    demands=defaultdict(int)
    missing=set()
    units={}
    changes=[]
    for row in rows:
        require(isinstance(row,dict),'Fila inválida')
        element=code(row.get('id'))
        mat=code(row.get('material'))
        unit=row.get('unidad')
        require(unit in ('ud','m','mm','kg') and units.setdefault(mat,unit)==unit,'Unidad incompatible')
        require((element,mat) not in seen,'Elemento y material repetidos')
        seen.add((element,mat))
        values=[row.get(k) for k in ('antes','después','rehacer')]
        for v in values:
            if v is not None:
                number(v)
        if None in values:
            missing.add(mat)
            changes.append(dict(id=element,material=mat,unidad=unit,estado='Metrado pendiente'))
            continue
        old,new,redo=values
        require(redo<=min(old,new),'Retrabajo superior a la parte común')
        added=max(0,new-old)
        demands[mat]+=added+redo
        changes.append(dict(id=element,material=mat,unidad=unit,agregar=added,
                            quitar=max(0,old-new),rehacer=redo))

    stock_cost=purchase_cost=cash=0
    unknown=bool(missing)
    cash_unknown=bool(missing)
    materials=[]
    for mat,unit in units.items():
        physical=reserved=available=reusable=0
        for lot in lots:
            if lot['material']!=mat:
                continue
            require(lot['unidad']==unit,'Unidad de bodega incompatible')
            qty=number(lot['cantidad'])
            held=number(lot['reservado'])
            require(held<=qty,'Reservas inconsistentes')
            if day(lot['ingreso'])>today:
                continue
            physical+=qty
            reserved+=held
            if lot['apto'] is True and day(lot['libre'])<=need:
                available+=qty-held
                if lot['reutilizable'] is True:
                    reusable+=qty-held
        line=dict(material=mat,unidad=unit,físico=physical,reservas=reserved,
                  disponible_apto=available,reutilizable_incluido=reusable)
        materials.append(line)
        if not any(lot['material']==mat for lot in lots):
            unknown=cash_unknown=True
            line.update(estado='Sin inventario verificado',demanda=None,faltante=None,proyectado=None,
                        físico=None,reservas=None,disponible_apto=None,reutilizable_incluido=None)
            continue
        if mat in missing:
            line.update(estado='Metrado pendiente',demanda=None,faltante=None,proyectado=None)
            continue
        demand=demands[mat]
        use=min(available,demand)
        buy=demand-use
        price=prices.get(mat,{})
        require(isinstance(price,dict),'Precio inválido')
        require(not price or price.get('unidad')==unit,'Unidad de precio incompatible')
        purchase=price.get('compra')
        stock=price.get('stock')
        for value in (stock,purchase):
            if value is not None:
                require(number(value)>0,'Valor unitario debe ser positivo')
        if stock is not None or purchase is not None:
            require(day(price.get('fecha'))<=today,'Valoración posterior al corte')
        payment=price.get('pago')
        if payment is not None:
            require(day(payment)>=today,'Fecha de pago anterior al corte')
        use_cost=None if use and stock is None else use*(stock or 0)
        buy_cost=None if buy and purchase is None else buy*(purchase or 0)
        unknown |= use_cost is None or buy_cost is None
        if use_cost is not None:
            stock_cost+=use_cost
        if buy_cost is not None:
            purchase_cost+=buy_cost
        if buy:
            if payment is None or (day(payment)==today and buy_cost is None):
                cash_unknown=True
            elif day(payment)==today:
                cash+=buy_cost
        line.update(demanda=demand,consumo=use,faltante=buy,proyectado=available-demand,
                    valor_unitario_stock=stock,costo_stock=use_cost,precio_compra=purchase,
                    compra_neta=buy_cost,fecha_precio=price.get('fecha'),pago=payment if buy else None,
                    moneda='CLP',base='neto sin IVA')
    labor=data.get('mano_obra')
    rework=data.get('costo_retrabajo')
    if labor is None or rework is None:
        unknown=True
    subtotal=stock_cost+purchase_cost+sum(number(v) for v in (labor,rework) if v is not None)
    require(before+subtotal<2**53,'Importe fuera de rango')
    return dict(cambios=changes,bodega=materials,riesgos_por_revisar=RISKS,
                presupuesto=dict(inicial=before,moneda='CLP',base='neto sin IVA',
                stock_conocido=stock_cost,compras_conocidas=purchase_cost,mano_obra=labor,
                retrabajo=rework,incremento_conocido=subtotal,subtotal_conocido=before+subtotal,
                diferencia=None if unknown else subtotal,total=None if unknown else before+subtotal,
                pago_materiales_hoy=None if cash_unknown else cash,
                estado='Costo por cotizar' if unknown else 'Estimación sin aprobar'))

def init_budget(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS warehouse(
        tenant TEXT,site TEXT,lot TEXT,payload TEXT NOT NULL, PRIMARY KEY(tenant,site,lot));
    CREATE TABLE IF NOT EXISTS proposals(
        tenant TEXT,site TEXT,request TEXT,actor TEXT NOT NULL,
        recorded TEXT DEFAULT CURRENT_TIMESTAMP, snapshot TEXT NOT NULL,
        PRIMARY KEY(tenant,site,request));
    """)

def handle(db,actor,action,body):
    require(actor in MEMBERS)
    tenant,site,role,_=MEMBERS[actor]
    require(role=='manager')
    core_link.configure(db)
    with db:
        db.execute('BEGIN IMMEDIATE')
        scope=(tenant,site)
        state=core_link.current_state(db,actor,scope)
        if action=='requests':
            rows=db.execute('SELECT request,actor,recorded,snapshot FROM proposals WHERE tenant=? AND site=? ORDER BY rowid DESC LIMIT 20',scope)
            return [dict(id=r,autor=a,utc=t,solicitud=json.loads(s)) for r,a,t,s in rows]
        require(action in ('estimate','save'))
        data=body.get('input')
        require(isinstance(data,dict),'Solicitud inválida')
        rev=code(data.get('propuesta'))
        plan=state['plans'].get(rev)
        require(data.get('vigente')==state['current'] and plan and plan['id']=='EL-01'
                and plan.get('previous')==state['current'] and plan['state']=='Pendiente de aprobación',
                'Verifica plano vigente y propuesta registrada')
        lots=[json.loads(r[0]) for r in db.execute('SELECT payload FROM warehouse WHERE tenant=? AND site=? ORDER BY lot',scope)]
        result=dict(obra=site,plano='EL-01',vigente=state['current'],propuesta=rev,
                    huella=plan['sha256'],metrado='manual',**compare(data,lots))
        if action=='save':
            key=code(body.get('id'))
            existing=db.execute('SELECT snapshot FROM proposals WHERE tenant=? AND site=? AND request=?',(*scope,key)).fetchone()
            snapshot=json.dumps(dict(entrada=data,lotes=lots,resultado=result),sort_keys=True)
            if existing:
                require(existing[0]==snapshot,'Identificador de solicitud ya utilizado')
            else:
                db.execute('INSERT INTO proposals(tenant,site,request,actor,snapshot) VALUES(?,?,?,?,?)',
                           (*scope,key,actor,snapshot))
                db.execute('INSERT INTO history(tenant,site,actor,action,item) VALUES(?,?,?,?,?)',
                           (*scope,actor,'solicitud_sin_aprobar',key))
            result['guardada']=key
        return result
