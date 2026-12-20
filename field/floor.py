"""Deterministic plane fitting in a registered project frame, metres, +Z up."""
from itertools import combinations
from math import atan2, degrees, hypot, isfinite
from statistics import median
from random import Random

# Limits belong exclusively to this controlled synthetic capture.
POLICY = dict(min_span_m=.8, residual_m=.004, max_drift=.003, min_fraction=.75)


def fit(points):
    x,y,z=(sum(col)/len(points) for col in zip(*points))
    xx=xy=yy=xz=yz=0.
    for px,py,pz in points:
        u,v,w=px-x,py-y,pz-z
        xx+=u*u
        xy+=u*v
        yy+=v*v
        xz+=u*w
        yz+=v*w
    determinant=xx*yy-xy*xy
    if determinant<=1e-9:
        return None
    a=(xz*yy-yz*xy)/determinant
    b=(yz*xx-xz*xy)/determinant
    return a,b,z-a*x-b*y


def robust(points,policy):
    if not 12<=len(points)<=128 or not all(len(p)==3 and all(
            type(v) in (int,float) and isfinite(v) and abs(v)<=1000 for v in p) for p in points):
        return None
    # Fixed sampling makes a repeated capture reproducible.
    sample=Random(7).sample(points,min(14,len(points)))
    best=[]
    for triple in combinations(sample,3):
        plane=fit(triple)
        if plane is None:
            continue
        a,b,c=plane
        group=[p for p in points if abs(p[2]-a*p[0]-b*p[1]-c)<=policy['residual_m']]
        if len(group)>len(best):
            best=group
    if len(best)<max(12,len(points)*policy['min_fraction']):
        return None
    spans=[max(col)-min(col) for col in list(zip(*best))[:2]]
    if min(spans)<policy['min_span_m']:
        return None
    plane=fit(best)
    if plane is None:
        return None
    a,b,c=plane
    residual=max(abs(z-a*x-b*y-c) for x,y,z in best)
    if residual>policy['residual_m']:
        return None
    return a,b,c,residual,min(spans),len(best)/len(points)


def assess(frames,*,registration,policy,reference=None,limit=None):
    def unavailable(reason):
        return dict(measurable=False,reason=reason)
    if not registration or registration.get('frame')!='site-xyz' or registration.get('units')!='m' or any(
            registration.get(k) is not True for k in ('gravity','pose','scale','control')):
        return unavailable('Falta calibración métrica, pose o referencia de obra.')
    if len(frames)<3:
        return unavailable('Faltan capturas independientes.')
    results=[robust(points,policy) for points in frames]
    if not all(results):
        return unavailable('Cobertura o geometría insuficiente.')
    a,b,c=(median(col) for col in list(zip(*results))[:3])
    drift=max(hypot(u-a,v-b) for u,v,*_ in results)
    if drift>policy['max_drift'] or max(abs(r[2]-c) for r in results)>policy['residual_m']:
        return unavailable('Plano inestable entre capturas.')
    # Conservative diagnostic envelope for this simulation, not a confidence interval.
    uncertainty=drift+max(2*r[3]/r[4] for r in results)+.0005
    slope=hypot(a,b)
    side='sin componente lateral fiable' if abs(a)<=uncertainty else ('izquierda' if a>0 else 'derecha')
    azimuth=degrees(atan2(-a,-b))%360 if slope>uncertainty else None
    status='sin límite de proyecto'
    if limit is not None:
        status='revisar desviación' if slope-uncertainty>limit+1e-9 else (
            'indeterminado en el límite' if slope+uncertainty>=limit-1e-9 else 'revisión humana')
    return dict(measurable=True,x_pct=a*100,y_pct=b*100,side=side,fall_deg=azimuth,
                height_m=c-reference if reference is not None else None,
                uncertainty_pct=100*uncertainty,coverage=min(r[5] for r in results),status=status)


def example(case):
    slopes={'level':0,'left':.02,'right':-.02,'limit':.01,'unscaled':.02,'occluded':.02,
            'noisy':-.02,'unstable':.02,'tilted':0}
    if case not in slopes:
        raise ValueError('Muestra desconocida')
    rng=Random(11)
    frames=[]
    for step in range(3):
        slope=slopes[case]+(.03*step if case=='unstable' else 0)
        points=[]
        for i in range(6):
            for j in range(6):
                x,y=i*.3,j*.3
                z=.14+slope*x+(.006*y if case in ('left','right') else 0)
                if case=='noisy':
                    z+=rng.uniform(-.0007,.0007)+(.15 if i==1 else 0)
                points.append((x,y,z))
        frames.append(points[:8] if case=='occluded' else points)
    registration=dict(frame='site-xyz',units='m',scale=case!='unscaled',pose=case!='tilted',gravity=True,control=True)
    return assess(frames,registration=registration,policy=POLICY,reference=0,limit=.01)
