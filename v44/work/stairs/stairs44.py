"""V44 图书中心（E12）楼梯与二层外台修复件。

依据：
- V37.1 现场修订件（V44/work/audit/donors.json 中 1611/1632/1633/1656/1659/1668/1677/1678）
- _work/v37/recess.py、_work/v37/stair_design.py、_work/v37/build.py
- V44 master/building_profiles.json#E12、campus.json、steps.json

坐标：X 向东、Y 向北、Z 向上，米。V37.1 -> V44 平移
(-300.89219, -210.51455, 0)，由 E12-T 塔锚点 source_anchor/dst 求得。

主控调用（derive.py 末尾 book.save 之前）：
    sys.path.insert(0, str(ROOT/'work/stairs'))
    import stairs44
    stairs44.apply(book, G, Z, B, pars)

本模块只追加/改写 E12 既有 ID（BL-E12-S1/S2/S3/deck），不读取或修改共享文件。
外部依赖仅 numpy；若 shapely 可用则用于填实多边形。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

try:
    from shapely.geometry import Polygon, LineString, box as sbox
    import shapely as _sh
except Exception:  # pragma: no cover - 仅在无 shapely 的极简测试环境
    Polygon = LineString = sbox = None
    _sh = None

HERE = Path(__file__).resolve().parent
DONORS = HERE / "donors"
GROUP = "33 图书中心 · 分段楼梯与外台"
DELTA = np.array([-300.89219, -210.51455, 0.0], dtype=float)

# V37.1 二层外台上原 2F→3F 窄梯贴在旧三层方块南立面 y=167.86；
# V44 二层玻璃体南立面在 y=-39.17，故将 y<171 的窄梯/侧墙整体北移 4.04m。
NARROW_SHIFT_Y = 4.04
NARROW_SPLIT_Y_V37 = 171.0

Z2 = 6.43       # V37.1 现场二层外台完成面（V44 低层平台结构顶 5.96）
Z3 = 13.225     # V37.1 三层左转平台 / 内折梯起点
Z4 = 18.0583
Z5 = 22.8917
Z6 = 27.725

# V44 主数据中需拆掉的直梯与三处错位切改（世界米制）
CUT_L1_SOUTH = (-460.0, -63.0, -340.0, -42.30, -1.0, 6.02)
CUT_L2_ENTRY = (-386.2, -29.4, -379.4, -8.4, 6.05, 11.56)
CUT_SHAFT = (-395.05, -32.10, -388.45, 14.90, 13.02, 25.90)

MAT = {
    "37 | 层间梯 · 微凿石": "nosings",
    "37 | 内梯 · 踏步鼻口": "nosings",
    "37 | 退台窄梯 · 浅灰石侧壁": "limestone",
    "37 | 压顶 · 素面细石": "limestone",
    "内梯 · 踏步鼻口": "nosings",
    "退台窄梯 · 浅灰石侧壁": "limestone",
    "37 | 内梯 · 温灰墙板": "concrete",
    "37 | 边跨 · 内衬幕玻璃": "glazing",
    "37 | 壁龛 · 木色衬边": "warm",
    "壁龛 · 木色衬边": "warm",
    "26 · 入口 · 银灰立挺": "silver",
    "26 · 入口 · 不锈钢压边": "silver",
    "26 · 外梯 · 低铁栏板": "rail",
    "37 | 内嵌梯 · 间接灯": "light",
    "37 | 馆前石板 0": "limestone",
    "37 | 馆前石板 1": "plaza",
    "37 | 馆前石板 2": "limestone",
    "37 | 馆前石板 3": "plaza",
    "37 | 馆前石板 4": "limestone",
    "37 | 防滑槽与暗缝": "dark",
    "37 | 压顶 · 素面细石": "limestone",
    "26 · 外梯 · 浅米灰石": "limestone",
    "26 · 平台 · 腐殖土": "planting",
    "26 · 入口 · 两翼玻璃": "glazing",
    "现场 · 门厅浅暖灰磨石": "plaza",
    "现场 · 门厅石面银灰收边": "limestone",
    "现场 · 门厅吊顶和圆柱": "concrete",
    "现场 · 门厅木皮与读卡机侧壁": "warm",
    "现场 · 门厅缎面不锈钢": "silver",
    "现场 · 门厅阴槽": "dark",
    "现场 · 门厅筒灯面": "light",
    "37 | 窗下密封条": "dark",
    "37 | 自动门 · 发丝不锈钢": "silver",
    "入口 · 暗部玻璃": "glazing",
    "26 · 檐下 · 柔光板": "light",
}


def _key(mat_name):
    if isinstance(mat_name, bytes):
        mat_name = mat_name.decode("utf-8")
    return MAT.get(mat_name, "limestone")


# ------------------------- 三角形与轴对齐盒求差 -------------------------
def _clip_plane(poly, axis, value, keep_ge):
    out = []
    n = len(poly)
    if n == 0:
        return out
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        da = a[axis] - value
        db = b[axis] - value
        ina = da >= -1e-9 if keep_ge else da <= 1e-9
        inb = db >= -1e-9 if keep_ge else db <= 1e-9
        if ina:
            out.append(a)
        if ina != inb:
            denom = da - db
            if abs(denom) > 1e-14:
                t = da / denom
                out.append(a + t * (b - a))
    return out


def _cut_interval(poly, axis, lo, hi):
    below = _clip_plane(poly, axis, lo, False)
    relo = _clip_plane(poly, axis, lo, True)
    above = _clip_plane(relo, axis, hi, True)
    inside = _clip_plane(relo, axis, hi, False)
    return inside, below, above


def subtract_box_triangle(tri, bounds):
    """返回三角形扣除轴对齐盒后的若干凸多边形（3D 顶点数组列表）。"""
    x0, y0, x1, y1, z0, z1 = bounds
    poly = [np.asarray(p, dtype=float) for p in tri]
    inx, bx, ax = _cut_interval(poly, 0, x0, x1)
    pieces = []
    for p in (bx, ax):
        if len(p) >= 3:
            pieces.append(np.asarray(p))
    if len(inx) < 3:
        return pieces
    iny, by, ay = _cut_interval(inx, 1, y0, y1)
    for p in (by, ay):
        if len(p) >= 3:
            pieces.append(np.asarray(p))
    if len(iny) < 3:
        return pieces
    inz, bz, az = _cut_interval(iny, 2, z0, z1)
    for p in (bz, az):
        if len(p) >= 3:
            pieces.append(np.asarray(p))
    return pieces


def _clip_buffer_entry(entry, bounds):
    verts, faces = entry
    out_v, out_f = [], []
    for tri_idx in faces:
        tri = verts[tri_idx]
        # 快速排除：完全在盒外且不穿插
        mn = tri.min(axis=0)
        mx = tri.max(axis=0)
        if (mx[0] <= bounds[0] or mn[0] >= bounds[2] or
                mx[1] <= bounds[1] or mn[1] >= bounds[3] or
                mx[2] <= bounds[4] or mn[2] >= bounds[5]):
            base = len(out_v)
            out_v.extend(tri.tolist())
            out_f.append([base, base + 1, base + 2])
            continue
        pieces = subtract_box_triangle(tri, bounds)
        for poly in pieces:
            if len(poly) < 3:
                continue
            # 去掉重复顶点
            keep = [0]
            for j in range(1, len(poly)):
                if np.linalg.norm(poly[j] - poly[keep[-1]]) > 1e-7:
                    keep.append(j)
            if len(keep) > 1 and np.linalg.norm(poly[keep[0]] - poly[keep[-1]]) < 1e-7:
                keep.pop()
            poly = poly[keep]
            if len(poly) < 3:
                continue
            base = len(out_v)
            out_v.extend(poly.tolist())
            for j in range(1, len(poly) - 1):
                out_f.append([base, base + j, base + j + 1])
    if not out_f:
        return None
    return np.asarray(out_v, dtype=float), np.asarray(out_f, dtype=int)


def _clip_book(book, ids, bounds):
    """从已生成的 MeshBook 条目里扣除一个轴对齐盒；保留外围全部三角形。"""
    hit = 0
    for key in list(book.buf.keys()):
        group, ident, part, mat = key
        if ident not in ids:
            continue
        new_items = []
        changed = False
        for entry in book.buf[key]:
            v, f = entry
            v = np.asarray(v, dtype=float)
            f = np.asarray(f, dtype=int)
            # 完全在盒外的条目原样保留
            mn, mx = v.min(axis=0), v.max(axis=0)
            if (mx[0] <= bounds[0] or mn[0] >= bounds[2] or
                    mx[1] <= bounds[1] or mn[1] >= bounds[3] or
                    mx[2] <= bounds[4] or mn[2] >= bounds[5]):
                new_items.append((v, f))
                continue
            changed = True
            res = _clip_buffer_entry((v, f), bounds)
            if res is not None:
                new_items.append(res)
        if changed:
            hit += 1
            if new_items:
                book.buf[key] = new_items
            else:
                del book.buf[key]
    return hit


# ----------------------------- 追加旧件 -----------------------------
def _append_donor(book, num, ident, part_prefix, shift_narrow=False):
    path = DONORS / f"{num}.npz"
    if not path.exists():
        return 0
    arr = np.load(path)
    v = np.asarray(arr["v"], dtype=float)
    f = np.asarray(arr["f"], dtype=int)
    ma = np.asarray(arr["ma"], dtype=int)
    mats = arr["mats"]
    total = 0
    for mi, mat_name in enumerate(mats):
        sel = f[ma == mi]
        if not len(sel):
            continue
        if shift_narrow:
            y_old = v[:, 1]
            is_narrow = y_old[sel].max(axis=1) < NARROW_SPLIT_Y_V37
            groups = [(True, sel[is_narrow]), (False, sel[~is_narrow])]
        else:
            groups = [(False, sel)]
        for shifted, faces in groups:
            if not len(faces):
                continue
            vv = v + DELTA
            if shifted:
                vv = vv.copy()
                vv[:, 1] += NARROW_SHIFT_Y
            tail = "2F-3F贴墙窄梯(北移4.04m)" if shifted else "3F-6F内折梯/原位"
            part = part_prefix + (" · " + tail if shift_narrow else "")
            lib = json.loads((HERE.parents[1]/'master/surfaces44.json').read_text('utf-8'))['index']
            key = (GROUP, ident, part, '@'+lib[str(mat_name)] if str(mat_name) in lib else _key(mat_name))
            ids,rev=np.unique(faces.ravel(),return_inverse=True)
            book.buf[key].append((vv[ids], rev.reshape(-1,3)))
            total += len(faces)
    return int(total)


def _plate(book, ident, part, mat, g, top, base):
    if g is None or getattr(g, "is_empty", True):
        return
    try:
        if _sh is not None:
            g = _sh.make_valid(g)
            if g.geom_type == "MultiPolygon":
                for q in g.geoms:
                    book.plate(GROUP, ident, part, mat, q, top, base)
                return
    except Exception:
        pass
    book.plate(GROUP, ident, part, mat, g, top, base)


def _box(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))



def prepare():
    """V43 母数据只读；无新增地物 ID，返回验收机位。"""
    cams = {
        "E12_stairs_terrace_plan": {
            "eye": [-405.0, -59.0, 56.0], "target": [-405.0, -34.0, 8.0],
            "fov": 44.0, "size": [1152, 800], "role": "俯视核查宽阶/外台/贴墙窄梯/入口与塔脚",
        },
        "E12_wide_stair_west": {
            "eye": [-454.0, -68.0, 3.2], "target": [-422.0, -48.0, 3.8],
            "fov": 58.0, "size": [1280, 800], "role": "西南人视查宽阶起步、植台侧帮与承托",
        },
        "E12_narrow_stair_south": {
            "eye": [-398.0, -57.0, 11.0], "target": [-406.0, -41.5, 9.5],
            "fov": 52.0, "size": [1280, 800], "role": "南侧低空查贴墙窄梯、三层左转与东立面竖井",
        },
        "E12_entrance_east": {
            "eye": [-350.5, -48.0, 10.2], "target": [-377.0, -16.0, 7.4],
            "fov": 52.0, "size": [1280, 800], "role": "东翼低空查入口门组、共享门厅与塔脚",
        },
        "E12_stairs_section_S": {
            "eye": [-404.0, -78.0, 13.5], "target": [-404.0, -24.0, 13.2],
            "fov": 45.0, "size": [1400, 800], "role": "南向剖面方向查平台标高、窄梯、内折梯与三层衔接",
        },
    }
    return {"objects": [], "ground": {}, "cameras": cams}


if __name__ == "__main__":
    print(json.dumps({"prepare": prepare(), "cats": sorted(set(MAT.values()))}, ensure_ascii=False)[:1200])
def apply(book,G,Z,B,pars):
    from core import read, D, clean
    from shapely import union_all
    from shapely.geometry import Point
    master=read(D/'steps.json')['library44']
    materials=read(D/'surfaces44.json')['index']
    datum=lambda xyz:np.interp(xyz,master['datum_old'],master['datum_new'])
    # Keep the current library shells, eight setbacks, tower and atrium. Replace the two unsourced ramps and the broad planar fill.
    for q in list(book.buf):
        layer,k,label,mat=q
        if k in ('BL-E12-S1','BL-E12-S2','BL-E12-S3','BL-E12-deck')or k.startswith('BL-E12-P'):
            del book.buf[q]
    def trim(keys,box):_clip_book(book,set(keys),box)
    trim(['BL-E12-L1'],(-462,-68,-340,-42.05,-1,6.12))
    trim(['BL-E12-L1'],(-364.35,-3.1,-357.91,26.8,-1,6.18))
    trim(['BL-E12-L2'],(-385.6,-29.0,-376.3,-8.95,5.93,11.62))
    trim(['BL-E12-L2'],(-395.42,-41.32,-387.35,-28.94,10.21,12.4))
    # Only the occupied edge bay opens toward the interior. The glazing on its south edge is retained above the opening.
    trim(['BL-E12-L3','BL-E12-L4','BL-E12-L5'],(-393.78,-29.28,-389.65,15.77,11.30,25.94))
    trim(['BL-E12-L3'],(-394.48,-32.10,-389.38,-28.68,11.0,15.36))
    trim(['BL-E12-L5'],(-394.2,10.8,-388.0,16.12,25.40,27.8))
    def plate(k,label,mat,p,s,b):
        if not p.is_empty:book.plate(GROUP,k,label,mat,clean(p),s,b)
    def slab(k,label,mat,x,y,X,Y,s,b):plate(k,label,mat,sbox(x,y,X,Y),s,b)
    def beam(k,part,mat,p,q,w,h=None):book.seg(GROUP,k,part,mat,p,q,w,h)
    def rail(k,p,q,h=6.0):
        a=np.array(p);b=np.array(q);d=np.linalg.norm(a-b)
        if d<.18:return
        line=LineString([a,b]);book.wall(GROUP,k,'台地安全玻璃','rail',line,h+.085,h+1.094)
        beam(k,'顶压扶手','silver',(*a,h+1.12),(*b,h+1.12),.075,.07)
        for u in np.linspace(0,1,max(2,round(d/1.24)+1)):
            xy=a+(b-a)*u;beam(k,'扶栏立柱','zinc',(*xy,h+.01),(*xy,h+1.09),.038,.058)
    counts={}
    def emit(num,k,title):
        p=DONORS/(str(num)+'.npz');assert p.exists(),p
        raw=np.load(p);v=raw['v'].astype(float);f=raw['f'];m=raw['ma']
        # Keep each complete linked sub-assembly (no triangle-centre split through glazing).
        world=v+DELTA
        # Register the photographed southern building line independently from the tower.
        # A single tower translation put the stair in RN-A05, so adjust only the southern groups.
        if num in (1633,1659,1672):
            west=v[:,0]<-96
            world[west,1]+=3.48
            pivot=(~west)&(v[:,1]<173)
            world[pivot,1]+=np.interp(v[pivot,1],[150.1,172.88],[3.48,1.98])
        if num in (148,*range(2713,2721)):world[:,1]+=3.48
        if 4122<=num<=4158:world[:,1]+=2.12
        if num in (4284,4285,4286,4287,4288,4289):
            world[:,1]+=np.interp(v[:,1],[172.88,183.0],[2.12,0])
        if num in (1595,1596):
            # Move only the lower turning landing. Planting troughs sit on the horizontal setback.
            south=v[:,1]<170
            world[south,1]+=4.04
            flower=(v[:,1]>=170)&(v[:,1]<180)
            world[flower,1]+=np.interp(v[flower,0],[-117,-88],[.6,1.4])
            # Do not leave the far eastern planting tray outside the smaller registered setback.
            sel=np.logical_not((v[f,1].mean(1)<180)&(v[f,0].mean(1)>-87))
            f=f[sel];m=m[sel]
        if num==4285:world[v[:,1]<167,1]+=3.48
        if num in (1611,1668,1677,1632):
            # Re-seat the narrow return against the new south elevation. Close the old landing gap in the transition, not on individual treads.
            world[:,1]+=np.interp(v[:,1],[169.45,178.9],[4.04,0])
        world[:,2]=datum(v[:,2])
        if num==4285:
            # Retain only raised eastern garden groups and the low south terrace; exclude planting on unrelated high roofs.
            mask=(v[f,2].mean(axis=1)<10.0)&((v[f,0].mean(axis=1)>-62.2)|(v[f,1].mean(axis=1)<166.2))
            f=f[mask];m=m[mask]
        # The old centreline stair opening is no longer a through passage above the proven 3F landing.
        for j,name in enumerate(raw['mats']):
            use=f[m==j]
            if not len(use):continue
            parts=[(k,title,use)]
            if num in [4284,4288]:
                cy=world[use,1].mean(axis=1)
                parts=[('BL-E12-P6','门侧南端树池',use[cy<-19]),('BL-E12-P7','门侧北端树池',use[cy>=-19])]
            if num in [1633,1659]:
                north=v[use,1].mean(axis=1)>203
                corner=(v[use,0].mean(axis=1)>-82)&~north
                parts=[('V44-LIB-N','北到达梯与廊内踏面',use[north]),('V44-LIB-PL','外台转角与北端压边',use[corner]),(k,title,use[~(north|corner)])]
            for key,desc,ff in parts:
                if not len(ff):continue
                sub,idx=np.unique(ff.ravel(),return_inverse=True)
                assert str(name)in materials,name
                book.emit(GROUP,key,desc+' / '+str(num),'@'+materials[str(name)],world[sub],idx.reshape(-1,3))
                counts[str(num)]=counts.get(str(num),0)+len(ff)
    for num in (1595,1596):emit(num,'BL-E12-S3','三层转角及高区到达平台')
    for num in (1611,1632,1668,1677):emit(num,'BL-E12-S3','贴墙三跑与内折梯')
    for num in (1633,1659,1672):emit(num,'BL-E12-S2','西面上行宽阶与平行植台')
    for num in (1656,1678,*range(4302,4308)):emit(num,'V44-LIB-D','东入口滑门与门厅首跨')
    for num in (1653,):emit(num,'V44-LIB-N','北廊入口梁与照明')
    for num in (148,*range(2713,2721)):emit(num,'V44-LIB-PL','南外台基座及退入玻璃')
    for num in (4284,4285,4286,4287,4288,4289):emit(num,'V44-LIB-PL','塔前错排铺面、花台与侧翼')
    for num in [*range(4122,4134),4135,4148,*range(4149,4159)]:emit(num,'BL-E12-S1','东南宽阶逐级面层与石帮')
    for num in [4134,*range(4136,4148)]:emit(num,'V44-LIB-PL','南侧基座门框及五金')
    terrace='BL-E12-deck';st='BL-E12-S3'
    # The south terrace stops against, rather than above, the west stair. The planted half has its own steps.
    slab(terrace,'贴墙侧接平台','stone',-423.50,-42.32,-362.72,-39.04,5.996,5.56)
    slab(terrace,'南露台实心石材压边','stone',-423.47,-56.91,-363.71,-42.31,5.992,5.876)
    slab(terrace,'南露台转角','stone',-363.74,-56.87,-361.76,-35.55,5.979,5.56)
    # West access and north/south stair bearings, not a floating plate.
    slab('BL-E12-S2','首级石缘','stone',-446.1,-56.84,-444.47,-49.69,.022,-.104)
    slab('BL-E12-S1','首级石缘','stone',-361.74,-58.82,-349.73,-57.49,.025,-.102)
    for xx in [-361.38,-355.76,-350.14]:
        h0=-.238;h1=5.674
        vs=[[xx+d,-57.63,-.37]for d in [-.16,.16]]+[[xx+d,-35.62,-.09]for d in [-.16,.16]]+[[xx+d,-57.63,h0]for d in [-.16,.16]]+[[xx+d,-35.62,h1]for d in [-.16,.16]]
        book.emit(GROUP,'BL-E12-S1','踏步下渐高梯梁','concrete',vs,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]])
    # The east apron actually leads to a door. Ground-level supports are kept clear of the covered north stair.
    q=clean(sbox(-381.0,-35.59,-349.66,-3.60).difference(Z['BL-E12-T-F'].buffer(.04)))
    plate(terrace,'东露台梁板','limestone',q,5.956,5.47)
    slab(terrace,'门廊等高转折','plaza',-381,-37.75,-364.78,-3.6,5.997,5.947)
    slab(terrace,'檐下门槛','stone',-367.76,-22.45,-364.7,-15.31,6.014,5.954)
    for xx in [-378.2,-368.32,-359.8,-351.28]:
        for yy in [-34.6,-26.35,-15.72,-5.03]:
            if Z['BL-E12-T-F'].buffer(.66).contains(Point(xx,yy)):continue
            beam(terrace,'东台地承柱 · 位置推定','concrete',(xx,yy,.0),(xx,yy,5.52),.54)
            slab(terrace,'梁下柱帽','limestone',xx-.49,yy-.49,xx+.49,yy+.49,5.49,5.18)
    for yy in [-34.6,-26.35,-15.72,-5.03]:beam(terrace,'横向承托','limestone',(-380,yy,5.327),(-350.11,yy,5.327),.46,.38)
    rail(terrace,(-349.82,-35.5),(-349.82,-3.64))
    rail(terrace,(-378.8,-56.85),(-363.38,-56.85))
    rail(terrace,(-423.43,-56.85),(-378.84,-56.85))
    for pid in range(1,6):
        # P1-4 remain the individual plan beds. Keep the circulation band at the foot of the narrow flight. P5 stops before the turn.
        key='BL-E12-P'+str(pid);g=Z[key]
        plate(key,'露台花池石边','limestone',g.difference(g.buffer(-.16,join_style='mitre')),6.45,5.95)
        plate(key,'花池种植层','green_est',g.buffer(-.16,join_style='mitre'),6.36,5.95)
    # The upper landing turns north before entering the inset bay. Restore the two short unsupported intervals.
    slab(st,'三层左转桥台','limestone',-394.27,-37.16,-388.34,-28.90,11.668,11.21)
    slab(st,'三层靠内平台','limestone',-393.66,-28.91,-389.86,-27.19,11.668,11.22)
    rail(st,(-394.27,-37.16),(-394.27,-31.55),11.668)
    rail(st,(-388.42,-37.16),(-388.42,-31.4),11.668)
    for xx in [-394.08,-388.72]:
        beam(st,'三层转角边梁','limestone',(xx,-39.06,11.04),(xx,-30.87,11.04),.33,.49)
        beam(st,'转角方柱 · 位置推定','concrete',(xx,-38.74,5.94),(xx,-38.74,11.25),.39)
    # Reconstruct a reveal instead of leaving the surgical cut open.
    for xx in [-394.63,-389.3]:
        slab(st,'三层洞口侧边收口','limestone',xx-.17,-31.54,xx+.17,-28.46,15.44,11.55)
    slab(st,'内转开口顶收边','limestone',-394.8,-31.55,-389.12,-28.55,15.48,15.06)
    slab(st,'六层外缘承托','limestone',-394.11,14.13,-389.45,17.48,25.31,24.88)
    slab(st,'六层西转开放平台','stone',-403.62,13.57,-393.41,17.44,25.674,25.57)
    rail(st,(-393.45,17.44),(-389.5,17.44),25.67)
    # Return the high ribbon to its true solid support behind the ground-floor glazing.
    k='BL-E12-L1'
    for x0,x1,y in [(-458.1,-423.49,-42.08),(-380.2,-365.46,-35.22)]:
        a=np.linspace(x0,x1,1+round((x1-x0)/1.52))
        for i,(l,r)in enumerate(zip(a,a[1:])):
            slab(k,'西侧回折首层玻璃','labGlass' if i%4 else 'labGlass2',l,y,r,y+.123,.01+4.82,.075)
            slab(k,'回折石质短墙','limestone',l,y-.07,r,y+.19,.23,.0)
            slab(k,'低厅竖挺','silver',l-.027,y-.087,l+.027,y+.04,4.88,.165)
        slab(k,'梁端石饰面收口','limestone',x0,y-.08,x1,y+.48,5.93,4.81)
    slab('BL-E12-L2','二层东门廊顶板','limestone',-380.14,-35.14,-366.54,-3.68,11.572,11.22)
    for xx in [-379.6,-372.65,-367.16]:
        for yy in [-33.9,-5.23]:
            beam('BL-E12-L2','门廊外柱 · 柱位估计','limestone',(xx,yy,5.94),(xx,yy,11.28),.47)
    # Stepped side walls at the narrow stair turn run back into the south facade.
    for xx in [-394.03,-388.51]:
        beam(st,'转台托臂','limestone',(xx,-42.22,11.116),(xx,-36.8,11.116),.265,.414)
    return dict(recovered=counts,frame=master['datum_new'],assembly_count=len(counts))

