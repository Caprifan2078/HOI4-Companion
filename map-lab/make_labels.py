"""Derive interior label anchors without changing any source boundary."""
import json
from pathlib import Path
from shapely.geometry import Polygon, box
from shapely.validation import make_valid
from shapely.ops import unary_union
ROOT=Path(__file__).parent
p=ROOT/'historical-reference.json';d=json.loads(p.read_bytes());labels={}
for key,polys in d['geometries'].items():
    candidates=[]
    for rings in polys:
        geom=Polygon(rings[0],rings[1:]);geom=make_valid(geom) if not geom.is_valid else geom
        if not geom.is_empty and geom.area>0: candidates.append(geom)
    if not candidates: raise ValueError(f'No polygon area: {key}')
    part=max(candidates,key=lambda x:x.area);geom=unary_union(candidates);pt=part.representative_point();points=[]
    def add(g):
        if g.is_empty or g.area<=0:return
        p=g.representative_point();r=geom.boundary.distance(p)
        point=[round(p.x,4),round(p.y,4),round(r,4)]
        if point not in points:points.append(point)
    add(part)
    # Interior points for large countries when the main label anchor is off-screen.
    for g in sorted(candidates,key=lambda x:x.area,reverse=True)[:12]:
        if g.area<part.area*.008:continue
        add(g);a,b,c,e=g.bounds;nx=min(8,max(1,int((c-a)/10)+1));ny=min(6,max(1,int((e-b)/7)+1))
        for ix in range(nx):
            for iy in range(ny):
                cell=box(a+(c-a)*ix/nx,b+(e-b)*iy/ny,a+(c-a)*(ix+1)/nx,b+(e-b)*(iy+1)/ny)
                fragment=g.intersection(cell)
                if fragment.area>g.area/(nx*ny)*.06:add(fragment)
    labels[key]={'point':[round(pt.x,4),round(pt.y,4)],'bounds':[round(v,4) for v in part.bounds],'candidates':sorted(points,key=lambda x:x[2],reverse=True)[:100]}
(ROOT/'historical-labels.json').write_text(json.dumps(labels,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
print('label anchors',len(labels),'candidates',sum(len(v['candidates']) for v in labels.values()))
