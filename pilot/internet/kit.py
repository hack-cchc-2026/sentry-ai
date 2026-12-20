"""Create a portable public presentation. No environment, provisioning or profile files."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'build'/'outputs'
PUBLIC=ROOT/'build'/'estudio-online'/'public'
KIT=OUT/'SENTRY-Presentacion'
CHECK=HERE/'evidencia'


def main():
    files={name:PUBLIC/name for name in (
        'editor.html Santiago.png Conjunto.jpg maqueta.svg hitos.html workspace.css workspace.js '
        'costanera.js archive.js torre.js imports.js trabajo.js dxf.js dossier.js scales.js '
        'estudio.css studio.css studio/mark.svg studio/ruido/noise-core.js '
        'fuentes.txt three-LICENSE.txt santiago.json Costanera.usdz Costanera.glb').split()}
    files.update({'INICIO.html':PUBLIC/'presentar.html','PRESENTACION.md':HERE/'PRESENTACION.md'})
    exe=ROOT/'build'/'companion'/'Release'/'SentryInternet.exe'
    if exe.is_file():
        files['SentryInternet.exe']=exe
    for name in ('pausa','en-vivo','movil','maqueta','avance'):
        files['evidencia/'+name+'.png']=CHECK/(name+'.png')
    manifest=[]
    for name,source in files.items():
        dest=KIT/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        copyfile(source,dest)
        manifest.append(sha256(dest.read_bytes()).hexdigest()+'  '+name)
    (KIT/'SHA256.txt').write_text('\n'.join(manifest)+'\n',encoding='utf-8')
    archive=OUT/'SENTRY-Presentacion.zip'
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for name in [*files,'SHA256.txt']:
            z.write(KIT/name,'SENTRY-Presentacion/'+name)
    with ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)+1
    checksum=sha256(archive.read_bytes()).hexdigest()
    (OUT/'SENTRY-Presentacion.zip.sha256').write_text(checksum+'  '+archive.name+'\n',encoding='ascii')
    print(len(files),'assets',archive.stat().st_size,checksum)


if __name__=='__main__':
    main()
