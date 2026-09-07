"""Photo-observed cladding relief and metrically scaled, original PBR surfaces.

Photographs establish material families and visible features. Microstructure and
joint dimensions are fitted estimates, never labelled as scans of this campus.
"""
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STATS = {'ribbed_end_faces': 0, 'uhpc_ribs': 0, 'horizontal_panel_joints': 0}


def spec():
    return json.loads((ROOT/'references/v6/refinement_spec.json').read_text())


def _maps(c, name, base, grain, roughness):
    """One physical metre per tile; no secondary paving grid inside a slab."""
    dest=c.OUT/'textures/pbr';dest.mkdir(parents=True,exist_ok=True)
    n=1024;rng=np.random.default_rng(4606+int(grain*100))
    noise=rng.normal(0,grain,(n,n))
    # Mineral grains, shallow pores and polished/honed finish. These are
    # authored mathematical textures and contain no photographed decoration.
    mineral=rng.random((n,n))
    noise += np.where(mineral<.023,-grain*4,np.where(mineral>.974,grain*2,0))
    color=np.clip(np.array(base)[None,None,:]+noise[:,:,None],0,255).astype('uint8')
    Image.fromarray(color).save(dest/(name+'_color.png'))
    height=noise*.000008
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*n/2
    dz=(np.roll(height,-1,0)-np.roll(height,1,0))*n/2
    normal=np.stack([-dx,-dz,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.uint8(np.clip((normal+1)*127.5,0,255))).save(dest/(name+'_normal.png'))
    orm=np.stack([np.full((n,n),255),np.clip(roughness+noise*.45,0,255),np.zeros((n,n))],axis=-1).astype('uint8')
    Image.fromarray(orm).save(dest/(name+'_orm.png'))
    return dict(texture=f'textures/pbr/{name}_color.png',normal_texture=f'textures/pbr/{name}_normal.png',
                orm_texture=f'textures/pbr/{name}_orm.png',normal_scale=.30)


def install(c):
    c.V6_STONE_MAPS=_maps(c,'honed_granite_v6',[190,190,184],5.0,210)
    c.V6_WHITE_MAPS=_maps(c,'white_granite_v6',[227,226,219],3.3,150)
    c.V6_UHPC_MAPS=_maps(c,'fine_uhpc_v6',[232,233,228],1.5,186)
    # World-scaled UVs are applied after geometry has been authored.
    c.V6_UHPC=c.material('research_ribbed_UHPC',(.88,.89,.86),.78)
    c.MATERIALS[c.V6_UHPC].update(c.V6_UHPC_MAPS)
    c.V6_JOINT=c.material('research_UHPC_horizontal_joint',(.30,.32,.31),.92)


def ribbed_end(c, name, world, long, short, height):
    d=spec()['research_end_cladding'];pitch=d['rib_pitch_m'];depth=d['rib_depth_m']
    levels=[.02]+list(np.arange(d['horizontal_panel_course_m'],height,d['horizontal_panel_course_m']))+[height]
    for side in [-1,1]:
        STATS['ribbed_end_faces']+=1
        # An end wall remains solid. Its relief stands in front of the existing
        # 300 mm cheek, so there is no z fighting with the structural surface.
        def p(v,y,relief):return world(side*(long/2+.157+relief),y,v)
        for v in np.arange(-short/2-.275,short/2+.275,pitch):
            end=min(v+pitch,short/2+.275)
            if end-v<.003:continue
            profile=[(v,0),(v+(end-v)*.28,depth),(v+(end-v)*.60,depth),(end,0)]
            for y0,y1 in zip(levels[:-1],levels[1:]):
                for (a,ra),(b,rb) in zip(profile[:-1],profile[1:]):
                    q=[p(a,y0+.006,ra),p(b,y0+.006,rb),p(b,y1-.006,rb),p(a,y1-.006,ra)]
                    if side>0:q.reverse()
                    c.quad('CAMPUS_'+name+'_UHPC_ribbed_skin',c.V6_UHPC,q)
            STATS['uhpc_ribs']+=1
        for y in levels[1:-1]:
            q=[p(-short/2-.275,y-.006,0),p(short/2+.275,y-.006,0),p(short/2+.275,y+.006,0),p(-short/2-.275,y+.006,0)]
            if side>0:q.reverse()
            c.quad('CAMPUS_'+name+'_UHPC_course_joints',c.V6_JOINT,q)
            STATS['horizontal_panel_joints']+=1


def finish(c):
    # Portable PBR materials are shared by GLB, FBX, Blender and KN5 exports.
    physical=set()
    for i,m in enumerate(c.MATERIALS):
        n=m['name'].lower()
        if n.startswith('forecourt_granite_'):
            m.update(c.V6_STONE_MAPS);physical.add(i)
        elif n in ['public_white_granite','library_honed_granite']:
            m.update(c.V6_WHITE_MAPS,roughness=.78);physical.add(i)
        elif n in ['research_ribbed_uhpc','uhpc_ring_folded_cladding']:
            m.update(c.V6_UHPC_MAPS);physical.add(i)
    # Per-face metre coordinates avoid stretched grain on narrow fins and
    # long slabs. A 1 m tile now has the same scale on horizontal/vertical faces.
    for (_,mat,_),batch in c.BATCHES.items():
        if mat not in physical:continue
        out=[]
        for p,n in zip(batch['vertices'],batch['normals']):
            axis=int(np.argmax(np.abs(n)))
            out.append([p[0],p[2]] if axis==1 else ([p[2],p[1]] if axis==0 else [p[0],p[1]]))
        batch['uvs']=out
    STATS['physical_uv_materials']=len(physical)
    c.REFINEMENT_STATS={**STATS,'spec':'references/v6/refinement_spec.json',
        'microstructure':'Original procedural PBR; not on-site scans',
        'tree_positions':'Unchanged; denser leaf sprays at original tree sites'}
