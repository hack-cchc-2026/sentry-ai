"""Verify operator-provided fixtures in memory. Do not bundle test plans."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

source = Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest() in Path(str(source)+'.sha256').read_text()
root = Path(__file__).resolve().parent
js = """
const view = require('./dxf.js')
const assert = require('node:assert/strict')
const drawings = JSON.parse(require('node:fs').readFileSync(0,'utf8'))
let count=0
for (const [name,text] of Object.entries(drawings)){
 const result=view.parse(text)
 assert.ok(result.entities.length>0)
 assert.ok(['mm','m'].includes(result.unit))
 count+=result.entities.length
}
const sample=Object.values(drawings)[0]
for (const bad of [sample.replace('$INSUNITS','$UNSET'),sample.replace('\\nLINE\\n','\\nSPLINE\\n'),
  sample.replace(/(\\n *30\\n)0\\.0\\n/g,'$1 7\\n'),sample.slice(0,-5),'Binary\\x00DXF']){
 assert.notEqual(bad,sample)
 assert.throws(()=>view.parse(bad))
}
console.log(Object.keys(drawings).length,'DXF,',count,'entities, missing units, unsupported geometry, Z and truncation OK')
"""
with zipfile.ZipFile(source) as data:
    drawings = {f:data.read(f).decode('utf8').replace('\r','') for f in data.namelist() if f.lower().endswith('.dxf')}
assert sum('/plans/' in f for f in drawings)==128
subprocess.run(['node','-e',js],input=json.dumps(drawings).encode(),cwd=root,check=True)
