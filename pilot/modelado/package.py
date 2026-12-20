"""Build the offline document using only reviewed, pinned project assets."""
import base64
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
web = here.parents[1] / 'previews' / 'sentry-frontend'
vendor = web / 'predio' / 'vendor'
def build(target, entry=None):
    def read(file):
        return file.read_text(encoding='utf-8-sig')
    page = read(here/'index.html')
    license_text = read(vendor/'three-LICENSE.txt')
    sections = {
        'STUDIO_CSS':read(here/'editor.css'),
        'THREE':'/*\n'+license_text+'\n*/\n'+read(vendor/'three-0.160.1.min.js'),
        'COSTANERA':read(here.parent/'costanera.js'),
        'MODEL':read(here/'tower.js')+'\n'+read(here/'model.js'),
        'CONTEXT':('const mapData='+read(here/'santiago.json')+';\n'+
                   'const reliefData='+read(here/'andes.json')+';\n'+
                   read(here/'landscape.js')+'\n'+read(here/'city.js')),
        'RENDERER':read(here/'renderer.js'),
        'EDITOR':read(entry or here/'editor.js'),
    }
    for tag,source in sections.items():
        token='/* '+tag+' */'
        assert page.count(token)==1
        page=page.replace(token,source.replace('</script','<\\/script'))
    icon=base64.b64encode((web/'mark.svg').read_bytes()).decode('ascii')
    page=page.replace('SENTRY_MARK','data:image/svg+xml;base64,'+icon)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(page,encoding='utf8',newline='\n')
    print(target,target.stat().st_size)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    build(path)
    if '--resource' in sys.argv:
        if path.stat().st_size>=1024*1024:
            raise ValueError('Embedded page exceeds the modeler limit')
        path.with_suffix('.rc').write_text('#pragma code_page(65001)\n101 RCDATA "'+path.as_posix()+'"\n',encoding='utf8')
