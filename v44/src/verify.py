from core import *
from sectioncheck import run as cuts
def run(v):
    file=Path(f'model/Yungu_{v}.blend');rec=read(K/f'{v}_reopen.json');pack=read(I/(v+'.json'))
    assert 'Roam' not in v and not pack.get('pilot')
    report=read(K/v/'result.json');assert report['sha']==rec['sha'] and report['passed_key_gate'] and not report['crossing_conflicts'],report.get('crossing_conflicts')
    retained=read(K/(v+'_actual.json'));assert retained['mesh_uv_material_slots_matched']==sum(len(u['objects'])for u in read(D/'library43.json').values())
    for f,digest in read(D/'facts44.json')['required_modules'].items():assert sha(f)==digest,f
    assert sha(file)==read(K/f'{v}_build.json')['sha']==rec['sha']
    assert not rec['external'] and not rec['libraries']
    for k,h in pack['input_hashes'].items():assert sha(D/k)==h,k
    q=obj(D);z=geos(q);g=grd(D);reg=read(D/'registration.json');b=bld(D);net=read(D/'network.json')
    assert len(q)==len(read(D/'campus.json')['objects'])
    bad=[i for i,h in z.items() if h.is_empty or not h.is_valid or not np.isfinite(h.bounds).all()]
    assert not bad,bad
    assert all(t.is_valid for t in g.values())
    table(K/'最终地面分区.csv',['类','面积㎡','部件','状态'],[[t['kind'],round(shape(t['geometry']).area,3),len(list(getparts(shape(t['geometry'])))),t['status']]for t in read(D/'ground.m.json')])
    join=sh.union_all(list(g.values()));overlap=sum(h.area for h in g.values())-join.area
    external_area=join.symmetric_difference(z['AOI']).area
    assert overlap<.015 and external_area<2.5
    noded={e['id'] for e in net['junctions']}
    reserved=[t for t in net['junctions'] if t['relation']=='grade_separated']
    assert len(reserved)==3 and all(x['blocked'] for x in reserved)
    assert not [x for x in net['segments']if x['axis'] in ['RN-T25','RN-CP13','RN-D14','RN-I08','HY-BR-23']]
    assert all(t['axis']in z and t['axis']in q for t in net['terminals'])
    assert len(read(D/'qc101.json'))==101 and len(net['audit_v39'])==152
    assert 'FAC-PT02'not in z and q['HS-H4-COLLEGE-SIGN-ORANGE']['geometry']is None
    assert len(read(D/'building_profiles.json'))==87
    assert len(read(D/'bridges.json'))==22
    qc=read(D/'qc101.json');assert sum(1 for p in qc if p['priority']=='high')==18
    assert {p['id']for p in qc}=={z['QC号'] for z in rows(I/'原片到母数据_独立101项.csv')}if (I/'原片到母数据_独立101项.csv').exists()else True
    hist={}
    if (I/'readonly.json').exists():
        for path,h in read(I/'readonly.json').items():
            if not Path(path).is_file():continue
            hist[path]=sha(path)==h
        assert all(hist.values())
    assert sha(V/'assets/components.blend')==read(D/'assets.json')['sha256']
    refs=Counter(row[0] for row in rec['mesh_records']);ids=set(q)|set(b)|{'GR-'+k for k in g}
    unknown=set(refs)-ids;assert not unknown,unknown
    assert 'GR-reserve'not in refs and 'HS-H5-SUNKEN-FLOOR' not in refs and 'HS-H5-SUNKEN-RIM' in refs
    assert 'G1' in refs and 'H8-W'in refs
    assert 'AC-C00'in refs
    cls=read(D/'building_profiles.json')
    info=[]
    for i,t in cls.items():
        tags=[i,t['foot_id'],t['roof_id']]+[j['id']for j in t['level_geometry']]
        meshes=sum(refs.get(k0,0) for k0 in tags)
        if t['rule']!='marker':assert meshes>0,i
        info.append([i,b[i]['name'],t['rule'],t['diagnostic_height_m'],t['height_status'],meshes,len([p for p in t['facades']if p['status']!='unknown']),t['entry_status'],' | '.join(t['limitations'])])
    table(K/'建筑与实存网格.csv',['位置键','名称','规则','诊断高','依据类型','主网格数含标记','有绑定的立面记录','入口','限制'],info)
    table(K/('漫游对象.csv' if v.endswith('Roam') else '实际工程对象.csv'),['源ID','对象','顶点','三角形','最小XYZ','最大XYZ','集合'],rec['mesh_records'])
    bands=Counter();skipped=[]
    for f in read(D/'bridges.json'):
        i=f['id'];rule=f['diagnostic_rule'];mode=f['production44']
        assert mode['emit']==f['allow_deck']
        bands[mode['assembly']]+=1
        if rule=='profile':assert refs[i]
        if mode['emit']:
            assert refs[i] and any(r[0]==i and not r[-1].startswith(('81 ','86 ')) for r in rec['mesh_records'])
        else:
            assert refs[i]==0
            skipped.append([i,q[i]['name'],f['status'],f['notes']])
    table(K/'未生成桥面.csv',['位置键','名称','状态','限制'],skipped)
    # Audit disconnected candidate groups after withdrawn false axes and updated terminal assessments.
    a={x['axis']:set()for x in net['terminals']}
    for e in net['junctions']:
        if not e['blocked']:a[e['a']].add(e['b']);a[e['b']].add(e['a'])
    visited=set();groups=[]
    for i in sorted(a):
        if i in visited:continue
        comp=set();todo=[i]
        while todo:
            u0=todo.pop();comp.add(u0);todo.extend(a[u0]-comp)
        groups.append(sorted(comp));visited|=comp
    groups.sort(key=len,reverse=True);dump(K/'物理接面分组.json',groups)
    ends=Counter(r['status'] for r in net['terminals'])
    cuts(v);clr=read(K/f'{v}_clearance.json')
    assert clr['K01']['min_model_gap_m']>0 and clr['science_gallery']['soffit_m_min']>0
    perf={};views=Path(f'checks/{v}_viewport.json')
    if views.exists():
        t=read(views);u=read('logs/'+v+'_viewport.json')
        perf=dict(gpu=t['backend'],fps_by_pose={k:p['fps_equiv'] for k,p in t['frames'].items()},mode=t['mode'],memory_mib=t.get('final_ram_mib'),gpu_total_sampled_peak_mib=max([int(r[1].split(',')[0])for r in u['samples']if r[1]]or[0]),gpu_before=u['before'],note='显存为全卡离散采样，非精确归因。GPUOffScreen含同步读取，不推算游戏帧率。')
        assert not t.get('error'),t.get('error')
    imagechecks=[]
    current=read(D/'cameras.json')
    for p in sorted(Path('images').glob(v+'_*.png')):
        if p.stem[len(v)+1:] not in current:continue
        im=Image.open(p);q0=np.asarray(im.resize((110,64))).std()
        assert q0>5,(p,q0)
        imagechecks.append([str(p),im.size,round(q0,1)])
    assert imagechecks, 'Missing reopened camera renders'
    a=read(K/'area.json')if (K/'area.json').exists()else {}
    statement=dict(project=file.name,sha256=rec['sha'],blend_bytes=file.stat().st_size,objects=rec['objects'],mesh_objects=rec['meshes'],triangles=rec['triangles'],cameras=rec['cameras'],packed_images=rec['packed'],linked_libraries=0,external_images=rec['external'],source_mapped=True,checked_readonly_files=len(hist),max_mesh_bounds_m=rec['max_input_bbox_delta_m'],reopen_seconds=rec['reopen_s'],memory_mib=rec['memory_mib'],viewport=perf,counts=dict(building_parts=len(b),marker_only=[i for i,t in cls.items()if t['rule']=='marker'],bridges=bands,unknown_cross_section_count=len(skipped),junction_types=Counter(e['relation']for e in net['junctions']),end_status=ends,physical_groups=[len(e)for e in groups]),ground=dict(shared_area_m2=join.area,area_overlap_m2=round(overlap,7),boundary_difference_m2=round(external_area,5),resolved_prior_m2=a.get('reviewed_existing_gap_m2'),reserve_m2=g['reserve'].area,unknown_m2_by_class={k:round(sum(v0.area for s,v0 in g.items()if s.startswith(k+'-')),2)for k in 'ABCD'}),clearances=clr,images=imagechecks)
    statement['ground']['estimated_plant_cover_m2']=g['green_est'].area
    statement['ground']['original_pending_within_estimate_m2']=sum(read(D/'provisional_cover.json')['source_classes_m2'].values())
    statement['unique_triangles']=rec['unique_triangles']
    statement['disabled_locators']=rec['disabled_locators']
    assert not [r for r in net['segments']if r['axis']in ('RN-I10','RN-I11')]
    assert all(abs(z[k].intersection(g['sport']).area)<.001 and z[k].distance(g['road'])<.001 and z[k].distance(g['sport'])<.001 for k in ['V41-P-I13S','V41-P-I13N'])
    assert all(refs[k] for k in ('V41-P-I13S','V41-P-I13N','V41-I2-GARDEN','V41-PLATE-H3','V41-PLATE-H2','BL-H3-E','V41-X38'))
    assert all(z[k].distance(Point(loc[2:4]))>.5 for k in ['BL-H3-E','BL-H1-E','BL-H5-N','BL-AUX-g']for loc in read(K/(v+'_trees.json'))['planted'])
    assert not any(item['relation']=='terminal_on_apron'and not item['blocked']for item in net['junctions']if item['id'].startswith('NJ-V41'))
    assert len(rec['disabled_locators'])==2
    assert rec['procedural_nodes']>60 and (not rec['external'])
    statement.update(actual_gate=report,retained_signatures=retained['mesh_uv_material_slots_matched'],limits='重点实物核验通过不代表全校实景验收。')
    dump(K/'verify.json',statement,True)
    print('FINAL',statement['counts'],statement['viewport'],statement['ground'],statement['triangles'])
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'V44')

