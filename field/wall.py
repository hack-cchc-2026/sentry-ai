"""Vertical rectangular wall, already registered to local ENU axes. No pixels."""
from math import atan2, degrees, dist, hypot, isfinite, isclose

# Basis and limits are fictional, applicable exclusively to this test element.
PLAN = dict(scope=('a','norte'), plan='EL-01', revision='R4', element='M-01',
            frame='pasillo-ENU-1', unit='mm', height=2600,
            start=(0,0,0), end=(0,3000,0),
            controls=((0,0,0),(2000,0,0),(0,3000,0),(0,0,2600)),
            policy='prueba-R4-v1', tolerance_mm=20, residual_limit_mm=3,
            uncertainty_limit_mm=5, endpoint_limit_mm=10)
CASES={'right':(60,60),'left':(-60,-60),'aligned':(0,0),'rotated':(-45,45),
       'border':(21,21),'small':(8,8),'scale':(60,60),'alignment':(60,60),
       'coverage':(60,60),'old':(60,60),'image':(60,60),'policy':(60,60)}

def fixture(case):
    """No geometry or quality flags supplied by the browser."""
    if not isinstance(case,str) or case not in CASES:
        raise ValueError('Caso desconocido')
    a,b=CASES[case]
    points=[(a,0,0),(b,3000,0),(b,3000,2600),(a,0,2600)]
    controls=[(0,0,0),(2000,0,0),(0,3000,0),(0,0,2600)]
    if case=='alignment':
        controls[-1]=(50,0,2600)
    if case=='coverage':
        points.pop()
    return dict(scope=('a','norte'),plan='EL-01',revision='R3' if case=='old' else 'R4',
                element='M-01',frame='pasillo-ENU-1',source='synthetic-'+case+'-v1',
                kind='image' if case=='image' else 'registered',authorized=True,
                mm_per_unit=None if case=='scale' else 1,uncertainty_mm=2,
                coverage=1,controls=controls,corners=points)

def finite(x):
    return type(x) in (int,float) and abs(x)<=1e8 and isfinite(x)

def points4(value):
    return isinstance(value,(tuple,list)) and len(value)==4 and all(
        isinstance(p,(tuple,list)) and len(p)==3 and all(map(finite,p)) for p in value)

def assess(plan,obs,current):
    result=dict(schema='wall-offset/1',synthetic=True,plan=plan['plan'],element=plan['element'],
                revision=current,observed_revision=obs.get('revision'),source=obs.get('source'),
                frame=plan['frame'],policy=plan.get('policy'),unit='mm',measurement=None,
                clearance=False,review=False)
    def reject(reason):
        return dict(result,status='unavailable',reason=reason)
    if obs.get('authorized') is not True or not obs.get('source') or obs.get('kind')!='registered':
        return reject('Se necesitan referencias autorizadas y una reconstrucción registrada.')
    if current!=plan['revision'] or current!=obs.get('revision'):
        return reject('La revisión del modelo o la observación no coincide con el plano vigente.')
    if any(not plan.get(k) or plan[k]!=obs.get(k) for k in ('scope','plan','element','frame')):
        return reject('Obra, elemento o sistema de referencia incompatible.')
    tol=plan.get('tolerance_mm')
    if not plan.get('policy') or not finite(tol) or tol<=0:
        return reject('Falta tolerancia aprobada para este elemento.')
    scale=obs.get('mm_per_unit')
    if plan['unit']!='mm' or not finite(scale) or scale<=0:
        return reject('Escala métrica sin verificar.')
    controls=obs.get('controls')
    if not points4(controls) or not points4(plan['controls']):
        return reject('Faltan puntos de control independientes.')
    def metric(p):
        return [v*scale for v in p]
    residual=max(dist(metric(a),b) for a,b in zip(controls,plan['controls']))
    if residual>plan['residual_limit_mm']:
        return reject('Error de alineación superior al límite del proyecto.')
    noise=obs.get('uncertainty_mm')
    if not finite(noise) or noise<0 or noise+residual>plan['uncertainty_limit_mm']:
        return reject('Incertidumbre insuficientemente acotada.')
    uncertainty=noise+residual
    if not points4(obs.get('corners')) or not finite(obs.get('coverage')) or not .95<=obs['coverage']<=1:
        return reject('Faltan esquinas o cobertura suficiente.')
    a,b=plan['start'],plan['end']
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dy)
    if length==0 or a[2]!=b[2] or plan['height']<=0:
        return reject('Plano de muro inválido.')
    tx,ty=dx/length,dy/length
    nx,ny=ty,-tx  # directed A→B crossed with project up, never camera-right
    def along(p):
        return (p[0]-a[0])*tx+(p[1]-a[1])*ty
    def offset(p):
        return (p[0]-a[0])*nx+(p[1]-a[1])*ny
    observed=list(map(metric,obs['corners']))
    approved=[list(a),list(b),[*b[:2],b[2]+plan['height']],[*a[:2],a[2]+plan['height']]]
    for p,q in zip(observed,approved):
        if hypot(along(p)-along(q),p[2]-q[2])>plan['endpoint_limit_mm']:
            return reject('Las esquinas no cubren el tramo de referencia.')
    offsets=list(map(offset,observed))
    if max(abs(offsets[0]-offsets[3]),abs(offsets[1]-offsets[2]))>uncertainty:
        return reject('La geometría no corresponde a un muro vertical simple.')
    run=along(observed[1])-along(observed[0])
    if run<=0:
        return reject('Extremos no identificados.')
    yaw=degrees(atan2(offsets[1]-offsets[0],run))
    worst=max(range(4),key=lambda i:abs(offsets[i]))
    peak=abs(offsets[worst])
    if peak-uncertainty>tol and not isclose(peak-uncertainty,tol,abs_tol=1e-8):
        status='possible_deviation'
        reason='Posible desviación en el extremo '+('A' if worst in (0,3) else 'B')+f' ({offsets[worst]:+.1f} mm).'
    elif peak+uncertainty<tol and not isclose(peak+uncertainty,tol,abs_tol=1e-8):
        status,reason='no_signal','Sin indicio fuera del margen en esta muestra. Requiere revisión humana.'
    else:
        status,reason='uncertain','El intervalo de incertidumbre alcanza la tolerancia. Repetir medición.'
    measurement=dict(approved=approved,observed=observed,normal=[nx,ny,0],corner_mm=offsets,
                     midpoint_mm=sum(offsets)/4,yaw_deg=yaw,worst=worst,coverage=obs['coverage'],
                     residual_mm=residual,uncertainty_mm=uncertainty,tolerance_mm=tol,mm_per_unit=scale)
    return dict(result,status=status,reason=reason,review=status=='possible_deviation',measurement=measurement)

def sample(scope,current,case):
    if scope!=PLAN['scope']:
        raise ValueError('Modelo de prueba no disponible en esta obra')
    obs=fixture(case)
    return assess({**PLAN,'policy':None} if case=='policy' else PLAN,obs,current)
