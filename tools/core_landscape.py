#!/usr/bin/env python3
"""Draw the academic-core landscape from reviewed, explicit drawing coordinates.

No tree positions or garden paths are generated randomly. Source vertices are
in the ORIGINAL HENN masterplan, 2000 x 1414 pixels, not a screenshot. This is
a drawing reconstruction; the image is not a surveyed/as-built landscape plan.
"""
from functools import lru_cache
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / 'references/v2/core/core_landscape_trace.json'
DISPLAY_SCALE = 1888 / 2000


@lru_cache(maxsize=1)
def trace_data():
    return json.loads(TRACE.read_text())


def _area(points):
    return sum(a[0]*b[1]-b[0]*a[1]
               for a,b in zip(points, points[1:]+points[:1])) / 2


def _cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _inside(p, polygon):
    x,y = p
    inside = False
    for a,b in zip(polygon, polygon[1:]+polygon[:1]):
        if (a[1]>y) != (b[1]>y):
            crossing=(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
            if x < crossing:
                inside = not inside
    return inside


def inside_traced_domain(px,py):
    """Use this to exclude generic/random landscaping from this owned area."""
    p=[px/DISPLAY_SCALE,py/DISPLAY_SCALE]
    return _inside(p,trace_data()['paved_domain']['source_pixels'])


def _rounded(points, radius=1.15):
    """Round traced corners by at most 1.15 source px; keep long edges fixed."""
    out=[]
    for i,b in enumerate(points):
        a,c=points[i-1],points[(i+1)%len(points)]
        la=math.dist(a,b);lc=math.dist(b,c)
        if min(la,lc)<1e-8:
            continue
        r=min(radius,la*.22,lc*.22)
        start=[b[j]+(a[j]-b[j])*r/la for j in range(2)]
        end=[b[j]+(c[j]-b[j])*r/lc for j in range(2)]
        for t in [0,.25,.5,.75,1]:
            out.append([(1-t)**2*start[j]+2*(1-t)*t*b[j]+t*t*end[j]
                        for j in range(2)])
    return out


def _triangles(points):
    """Ear-clip concave lawn boundaries, without an optional GIS dependency."""
    ps=[list(p) for p in points]
    if _area(ps)<0:
        ps.reverse()
    remaining=list(range(len(ps)));out=[]
    while len(remaining)>3:
        found=False
        for j,i in enumerate(remaining):
            ia,ib,ic=remaining[j-1],i,remaining[(j+1)%len(remaining)]
            a,b,c=ps[ia],ps[ib],ps[ic]
            if _cross(a,b,c)<=1e-9:
                continue
            def in_triangle(p):
                return min(_cross(a,b,p),_cross(b,c,p),_cross(c,a,p)) >= -1e-9
            if any(in_triangle(ps[k]) for k in remaining if k not in (ia,ib,ic)):
                continue
            out.append([a,b,c]);remaining.pop(j);found=True;break
        if not found:
            # Collinear source samples may remain along an exact straight edge.
            for j,i in enumerate(remaining):
                if abs(_cross(ps[remaining[j-1]],ps[i],ps[remaining[(j+1)%len(remaining)]]))<1e-8:
                    remaining.pop(j);found=True;break
            if not found:
                raise ValueError('Non-simple traced polygon; check the reference overlay')
    if len(remaining)==3:
        out.append([ps[i] for i in remaining])
    return out


def _surface(c,name,mat,points,y,tile=4):
    for tri in _triangles(points):
        # Source X,Y (image down) maps to builder X,Z. Reverse for +Y normals.
        verts=[[x,y,z] for x,z in reversed(tri)]
        uv=[[p[0]/tile,p[2]/tile] for p in verts]
        c.quad(name,mat,verts+[verts[-1]],uv+[uv[-1]])


def build_core_landscape(c):
    d=trace_data()
    def world(points):
        return [list(c.xy(x*DISPLAY_SCALE,y*DISPLAY_SCALE)) for x,y in points]
    paved=world(d['paved_domain']['source_pixels'])
    _surface(c,'LAND_core_plan_paving',c.STONE,paved,.052,2.4)
    edging=c.material('core_flush_granite_edging',(.48,.49,.46),.88)
    for lawn in d['lawns']:
        points=world(_rounded(lawn['source_pixels']))
        _surface(c,'LAND_core_'+lawn['id']+'_lawn',c.GRASS,points,.076,5.5)
        c.ribbon('LAND_core_'+lawn['id']+'_flush_edge',edging,points,.14,
                 y=.080,closed=True,tile=2)
    for t in d['trees']:
        x,y=t['source_pixel']
        c.tree(x*DISPLAY_SCALE,y*DISPLAY_SCALE,t['model_size'])
    c.label('图纸描摹中央花园',724*DISPLAY_SCALE,692*DISPLAY_SCALE,2,'landscape')
    return {'lawns':len(d['lawns']),'trees':len(d['trees']),
            'trace_file':str(TRACE.relative_to(ROOT))}


def write_review_artifacts():
    """Rebuild the readable overlay and independent top-down layout from JSON."""
    from PIL import Image, ImageDraw, ImageFont
    d=trace_data()
    source=ROOT/d['sources'][0]['local_file']
    original=Image.open(source).convert('RGBA')
    overlay=Image.new('RGBA',original.size)
    draw=ImageDraw.Draw(overlay)
    domain=d['paved_domain']['source_pixels']
    draw.line([tuple(p) for p in domain+domain[:1]],fill=(240,133,10,255),width=1)
    for lawn in d['lawns']:
        pts=_rounded(lawn['source_pixels'])
        draw.polygon([tuple(p) for p in pts],fill=(30,155,75,28))
        draw.line([tuple(p) for p in pts+pts[:1]],fill=(8,132,62,240),width=1)
    for t in d['trees']:
        x,y=t['source_pixel']
        draw.ellipse((x-1.7,y-1.7,x+1.7,y+1.7),outline=(203,41,30,255),width=1)
    crop=(588,530,906,863)
    out=Image.alpha_composite(original,overlay).crop(crop).resize((1590,1665))
    draw=ImageDraw.Draw(out)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(fontpath,13) if Path(fontpath).exists() else None
    for lawn in d['lawns']:
        # Put labels on a known polygon triangle, so narrow islands remain legible.
        tri=max(_triangles(lawn['source_pixels']),key=lambda tri:abs(_area(tri)))
        x=sum(p[0] for p in tri)/3;y=sum(p[1] for p in tri)/3
        draw.text(((x-crop[0])*5,(y-crop[1])*5),lawn['id'],fill=(0,68,116),font=font)
    for t in d['trees']:
        x,y=t['source_pixel']
        draw.text(((x-crop[0])*5+7,(y-crop[1])*5-12),t['id'],fill=(152,36,20),font=font)
    target=ROOT/'references/v2/core/core_landscape_reference_overlay.png'
    out.convert('RGB').save(target)
    # A clean geometry plan is deliberately separate from the copyright reference.
    clean=Image.new('RGB',(1590,1665),(202,211,187));draw=ImageDraw.Draw(clean)
    def screen(ps):return [((x-crop[0])*5,(y-crop[1])*5) for x,y in ps]
    draw.polygon(screen(domain),fill=(191,190,181))
    for lawn in d['lawns']:
        draw.polygon(screen(_rounded(lawn['source_pixels'])),fill=(92,130,61),outline=(116,122,108))
    for t in d['trees']:
        x,y=screen([t['source_pixel']])[0];r=t['drawn_crown_radius_px']*5
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(43,90,40),outline=(31,63,33))
        draw.ellipse((x-2,y-2,x+2,y+2),fill=(123,77,39))
    # Existing architecture outlines are for orientation, not landscaping meshes.
    for cx,cy,r in [(790,694,50)]:
        x,y=screen([[cx,cy]])[0];r*=5
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(238,237,225),outline=(85,94,87),width=3)
    target2=ROOT/'references/v2/core/core_landscape_clean_plan.png'
    clean.save(target2)
    return [str(target),str(target2)]


if __name__=='__main__':
    print('\n'.join(write_review_artifacts()))
