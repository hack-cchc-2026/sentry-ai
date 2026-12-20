"""Rebuild optional offline context. Inputs are public OSM Overpass JSON
and Mapzen Terrarium PNG tiles in a local cache, never site/customer data.
The editor and the build do not need this script, network or geospatial tools.
"""
import base64
import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon, box
import numpy as np
from PIL import Image

root = Path(sys.argv[1])
target = Path(__file__).resolve().parent
lat, lon = -33.41693, -70.60679
metres = 111320 * math.cos(math.radians(lat))
bounds = box(-680, -710, 770, 770)
features = json.loads((root/'site.json').read_text(encoding='utf8'))
buildings, roads, river = [], [], []
special = {159707319:'mall', 159707316:'t3', 159707317:'t1', 267041888:'t4',
           167409811:'vault', 462463138:'terrace', 462463133:'light',
           462463136:'light', 25107479:'wtc'}
def number(s):
    try:
        return max(0, float(str(s).split(' ')[0]))
    except ValueError:
        return 0
def pack(points):
    return [round(c) for pt in points for c in pt]
for feature in features['elements']:
    tags = feature['tags']
    key = feature['id']
    shape = LineString([((p['lon']-lon)*metres, (lat-p['lat'])*110925)
                        for p in feature['geometry']])
    if not shape.intersects(bounds):
        continue
    if tags.get('waterway')=='river' or 'highway' in tags:
        if tags.get('tunnel')=='yes' or number(tags.get('layer'))>2:
            continue
        path = shape.intersection(bounds)
        for part in getattr(path,'geoms',[path]):
            if part.length < 2:
                continue
            coords = pack(part.simplify(1).coords)
            if tags.get('waterway')=='river':
                river.append(coords)
            else:
                size = {'motorway':12,'primary':10,'trunk':11,'secondary':9}.get(tags['highway'],6)
                roads.append([size, int(tags.get('bridge')=='yes'), coords])
        continue
    if 'building' not in tags and key not in special:
        continue
    if not shape.is_ring or key in (1179710949,1419284265) or tags.get('building')=='roof':
        continue
    polygon = Polygon(shape)
    if polygon.area < 70:
        continue
    ring = polygon.simplify(.52 if key in special else 1.3).exterior
    coords = pack(list(ring.coords)[:-1])
    if len(coords)<6:
        continue
    height = number(tags.get('height'))
    levels = number(tags.get('building:levels'))
    buildings.append([special.get(key,''), round(height,1), round(levels), coords])
# Farther out, retain the locations and extents of mapped multi-storey
# buildings. These coarse boxes fade out towards the edge of the extract.
outer = json.loads((root/'skyline.json').read_text(encoding='utf8'))
distant = []
for f in outer['elements']:
    b,t = f['bounds'], f['tags']
    h,levels = number(t.get('height')), number(t.get('building:levels'))
    if h < 9 and levels < 3:
        continue
    x = round(((b['minlon']+b['maxlon'])/2-lon)*metres)
    z = round((lat-(b['minlat']+b['maxlat'])/2)*110925)
    w = round((b['maxlon']-b['minlon'])*metres)
    d = round((b['maxlat']-b['minlat'])*110925)
    if bounds.intersects(box(x-w/2-1,z-d/2-1,x+w/2+1,z+d/2+1)):
        continue
    if min(w,d)>3 and max(w,d)<180 and max(levels*3.16,h)<300:
        distant.append([x,z,w,d,round(h,1),round(levels)])
print(len(distant),'distant buildings')
dataset = dict(outerDate=outer['osm3s']['timestamp_osm_base'],distant=distant,
               source='© OpenStreetMap contributors | ODbL 1.0 | https://www.openstreetmap.org/copyright',
               date=features['osm3s']['timestamp_osm_base'],origin=[lat, lon],
               buildings=buildings, roads=roads, river=river)
(target/'santiago.json').write_text(json.dumps(dataset,separators=(',',':')),encoding='utf8')
print(len(buildings), 'buildings,', len(roads), 'roads,', len(river), 'waterways')
# Sample terrain in polar coordinates to keep angular resolution at the horizon.
# Quantize elevations in 25 m steps, preserving only the overall relief.
levels, samples = 54, 896
radii = np.geomspace(1800, 62000, levels)
angle = np.arange(samples)*math.tau/samples
dx = np.outer(radii,np.sin(angle))
dz = np.outer(radii,np.cos(angle))
def pixel(lng,phi):
    return (lng+180)/360*131072, (1-np.arcsinh(np.tan(np.radians(phi)))/math.pi)*65536
x,y = pixel(lon+dx/metres,lat-dz/110925)
x0,y0 = pixel(lon,lat)
cache = {}
def height_at(a,b):
    ij = int(a)//256, int(b)//256
    if ij not in cache:
        tile = root / ('9-%d-%d.png'%ij)
        if not tile.exists():
            import urllib.request
            url='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/9/%d/%d.png'%ij
            print(url,flush=True)
            tile.write_bytes(urllib.request.urlopen(url, timeout=25).read())
        rgb=np.asarray(Image.open(tile),dtype=float)
        cache[ij] = rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768
    return cache[ij][int(b)%256,int(a)%256]
def sample(a,b):
    a,b=a-.5,b-.5
    u,v=a%1,b%1
    return ((height_at(a,b)*(1-u)+height_at(a+1,b)*u)*(1-v)+
            (height_at(a,b+1)*(1-u)+height_at(a+1,b+1)*u)*v)
elevation=np.vectorize(sample,otypes=[float])(x,y)
base=sample(x0,y0)
print('terrain',base,elevation.min(), elevation.max(),len(cache))
data=np.uint8(np.clip(np.rint((elevation-base)/25),0,255))
(target/'andes.json').write_text(json.dumps(dict(source='Terrain Tiles, Mapzen / USGS SRTM',
    radii=np.rint(radii).astype(int).tolist(),samples=samples,
    step=25,data=base64.b64encode(data.tobytes()).decode('ascii'))),encoding='ascii')
