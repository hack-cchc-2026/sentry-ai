"""Server only. No remote transport enabled."""
from collections import deque
from functools import lru_cache
import os
import re
from time import monotonic
import unicodedata

def provider_options():
    return dict(model=os.getenv('SENTRY_MODEL',''),configured=bool(os.getenv('SENTRY_PROVIDER_KEY')),
                max_tokens=300,remote_enabled=False)

class Provider:
    def answer(self, *, model, authorized_passages, question, max_tokens):
        raise RuntimeError('Proveedor remoto desactivado')

@lru_cache(maxsize=32)
def bucket(actor):
    return deque()

def terms(text):
    text=unicodedata.normalize('NFKD',text.lower()).encode('ascii','ignore').decode()
    return set(re.findall('[a-z0-9]+',text))-set('que el la de del en y los las por a es un una cual tengo hay se como para al mi esta donde sobre'.split())

def retrieve(db, actor, question, *, plan_only=False):
    from field import require, apply
    if plan_only:
        from field import MEMBERS
        import core_link
        site=core_link.current_state(db,actor,MEMBERS[actor][:2])
        site['manager']=MEMBERS[actor][3]
    else:
        site=apply(db, actor, 'read', {})
    require(isinstance(question,str) and 0<len(question.strip())<=240,'Pregunta inválida')
    times=bucket(actor)
    now=monotonic()
    while times and times[0]<now-60:
        times.popleft()
    require(len(times)<20,'Límite de 20 consultas por minuto')
    times.append(now)
    rev=site['current']
    docs=[('EL-01 '+rev,'Plano vigente de canalización del pasillo. Encargado de obra: '+site['manager']),
          ('Guía de revisión v1 · '+rev,'Plano obsoleto: requiere revisión antes de continuar. El encargado decide.')]
    for f in ([] if plan_only else site['findings']):
        if f['revision']==rev:
            docs.append(('Hallazgo '+f['id']+' · EL-01 '+rev,
                         f['description']+' · '+f['state']+' · '+f.get('note','')))
    words=terms(question)
    return [dict(reference=ref,text=text) for ref,text in docs
            if words and words<=terms(ref+' '+text)][:3]
