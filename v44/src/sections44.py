"""Draw actual triangle/plane intersections in the saved library, not an ideal stair diagram."""
from landings44 import *
from PIL import ImageDraw,ImageFont
def run(ver):
 db=Saved(ver);names=routes()
 jobs=[
 ('01   西南宽阶向东',names['west'][0:4],(-1,10),('BL-E12-S2',)),
 ('02   东南宽阶向北',names['east'][0:5],(-1,10),('BL-E12-S1',)),
 ('03   北廊到达梯向南',names['north'][0:4],(-1,10),('V44-LIB-N',)),
 ('04   东侧平台及门槛向西',[(-355.72,-18.93455,6.01),(-376.14,-18.93455,6.01)],(3,12.2),('V44-LIB-D','BL-E12-deck','V44-LIB-PL')),
 ('05   二层贴墙窄梯向东',names['narrow'],(4.9,15),('BL-E12-S3',)),
 ('06   三层左转入楼向北',[names['turn'][0],names['inside'][3]],(9.8,20.4),('BL-E12-S3',)),
 ('07   内侧边跨上行向北',[names['inside'][0],names['inside'][-2]],(9.5,29.7),('BL-E12-S3',)),
 ('08   北岸台阶向水面',[(-388.34,45,0),(-388.34,70.66,-1.86)],(-3.4,1.25),('V44-E12-Q',))]
 out=Image.new('RGB',(1920,1414),'#f8f8f4');d=ImageDraw.Draw(out);ink='#173344';accent='#913f1c'
 d.text((42,24),'图书中心    /    实物剖切',font=font(36,True),fill=ink)
 d.text((612,39),'重开 '+str(db.ver)+'  ·  楼级为相对高程（米）    /    截面分别取中线，竖向放大显示',font=font(22),fill='#416274')
 lines=[]
 for ix,(label,points,heights,ids)in enumerate(jobs):
  p=np.asarray(points);a=p[0,:2];b=p[-1,:2];vec=b-a;L=np.linalg.norm(vec);vec/=L;normal=np.array([-vec[1],vec[0]])
  x=34+944*(ix%2);y=103+313*(ix//2);x1=x+906;y1=y+291;sz0,sz1=heights
  def u(s):return x+63+float(s)/L*(x1-x-81)
  def z(h):return y1-29-(h-sz0)/(sz1-sz0)*207
  d.rounded_rectangle((x,y,x1,y1),7,fill='white',outline='#d7e0df')
  d.text((x+16,y+10),label,font=font(24,True),fill=ink)
  d.text((x1-22,y+16),'剖线 %.1f m'%L,font=font(18),anchor='ra',fill='#527080')
  for lev in [-3.,-1.86,0.,5.996,11.668,16.368,21.068,25.668]:
   if sz0<lev<sz1:
    h=z(lev);d.line((u(0),h,u(L),h),fill='#d9e1e3');d.text((x+54,h),str(round(lev,2)),font=font(16),anchor='rm',fill='#4b616d')
  cur=[];nsegs=0
  for t,tri in db.tiles(LineString([a,b]).buffer(.22).bounds,lambda t:isground(t)or t['id'].startswith(('BL-E12','V44-LIB','E12-T','V44-E12','HY-Q'))):
   tri=tri.astype(float);h=tri[:,:,2];m=(h.min(1)<sz1)&(h.max(1)>sz0);tri=tri[m];s=(tri[:,:,:2]-a)@normal
   good=(s.min(1)<0)&(s.max(1)>=0);tri=tri[good];s=s[good]
   if not len(tri):continue
   i,j=np.nonzero((s<0)!=(np.roll(s,-1,axis=1)<0))
   q=s[i,j]/(s[i,j]-s[i,(j+1)%3])
   a0=(tri[i,j]+q[:,None]*(tri[i,(j+1)%3]-tri[i,j])).reshape(-1,2,3);ss=(a0[:,:,:2]-a)@vec
   pp=np.stack([ss,a0[:,:,2]],axis=2);pp=pp[(ss.max(1)>=0)&(ss.min(1)<=L)]
   if not len(pp):continue
   cuts=sh.intersection(sh.linestrings(pp),box(0,sz0,L,sz1))
   for path in cuts:
    if path.length<.004:continue
    xy0=[(u(s),z(hh)) for s,hh in path.coords];cur.append((int(t['id']in ids),xy0));nsegs+=1
  for h0,pts in sorted(cur,key=lambda q:q[0]):d.line(pts,fill=accent if h0 else '#728e9d',width=2 if h0 else 1)
  lines.append([label,a,b,sz0,sz1,nsegs])
 d.text((42,1372),'棕色为本段主要构件，蓝灰为相邻构件。截面来自实存三角面，剖线和层高为工程参照，室内只复原局部。',font=font(21),fill=ink)
 out.save(db.out/'sections.png');dump(db.out/'section_lines.json',lines,True)
if __name__=='__main__':run(sys.argv[1])
