"""Isolated fixture for a house extension, using a synthetic electrical DXF."""
import io
import json
import sqlite3
from pathlib import Path
import ezdxf
from field import apply,init
from budget import init_budget

def seed(db):
    init(db)
    init_budget(db)
    doc=ezdxf.new('R2010',units=4)
    doc.modelspace().add_line((0,0),(3500,0))
    out=io.StringIO()
    doc.write(out)
    apply(db,'luz','register',dict(revision='R5',origin='Casa sintética',text=out.getvalue()))
    base=dict(material='panel',unidad='ud',cantidad=1,reservado=0,apto=True,
              ingreso='2026-04-01',libre='2026-04-01',reutilizable=False)
    with db:
        for tenant,site,name,attrs in [
            ('a','norte','general',dict(cantidad=3,reservado=2)),
            ('a','norte','retazo',dict(reutilizable=True)),
            ('a','norte','tardío',dict(libre='2026-06-01')),
            ('a','norte','dañado',dict(apto=False)),
            ('a','norte','en camino',dict(ingreso='2026-06-01',libre='2026-06-01')),
            ('a','sur','ajeno',dict(cantidad=80,reservado=30)),
            ('b','norte','ajeno',dict(cantidad=100))]:
            db.execute('INSERT INTO warehouse VALUES(?,?,?,?)',
                       (tenant,site,name,json.dumps({**base,**attrs})))

if __name__=='__main__':
    path=Path('house.sqlite3')
    path.touch(exist_ok=False)
    seed(sqlite3.connect(path))
