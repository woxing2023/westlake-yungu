from massing import *
def build(book,Z,G):
 # 38b / 38l / 37f. Include only measured-in-plan arms. The facade slot at the gate has no access implied.
 data=read(D/'street_parts.json')
 ly='18 东界 · 停车带与栏段估计'
 for k in data['fences']:
  pal=Z[k];length=pal.length;n=math.ceil(length/3.2)
  for h in [.155,1.69]:
   book.wall(ly,k,'栏板横梁','steel',pal.buffer(.042,cap_style='flat').boundary,h,h+.059)
  for j in range(n):
   lo=j*length/n;hi=(j+1)*length/n
   for m in range(18):
    s=lo+(hi-lo)*m/18;v=pal.interpolate(s)
    book.seg(ly,k,'灰色竖栏 · 节距估计','silver' if m else 'frame',(v.x,v.y,.01),(v.x,v.y,1.72),.038 if m else .118)
    if k=='FAC-E2':
     def arch(t):
      a=pal.interpolate(t);return (a.x-.041,a.y,.82+.46*math.sin(math.pi*t/3.99))
     book.seg(ly,k,'可见波纹栏杆','metal',arch(s),arch(lo+(hi-lo)*(m+1)/18),.026)
 for k in data['parking']:
  p=Z[k].intersection(G['parking']);x,y,X,Y=p.bounds
  if p.is_empty:continue
  start=y+1.07;n=math.floor((Y-y-2.1)/2.68)
  end=X-2.97 if k=='SF-Park01' else X-1.1
  park=[]
  for j in range(n+1):
   q=start+j*2.68;slot=box(end-5.23,q-.048,end,q+.048)
   park.append(slot)
   if j<n:
    for l in [.69,1.93]:
     plate=box(end-1.03,q+l-.28,end-.82,q+l+.28)
     if p.covers(plate):book.plate(ly,k,'车挡 · 形态见38b','frame',plate,.108,.003)
  park.append(box(end-.08,start,end,start+n*2.68))
  book.plate(ly,k,'黄色停车线 · 数量估计','yellow',clean(sh.union_all(park).intersection(p)),.013)
 # low luminaires on the north side of the H2/H3 street, uprights tied to the site rather than to a camera
 for x,y in data['lampfoot']:
  tube(book,ly,'FAC-L1','庭灯黑杆 · 38f/r','frame',x,y,.058,.005,3.70)
  book.taper(ly,'FAC-L1','锥形浅盘灯帽','lamp',[ring_points(x,y,r,r,h,N=12) for h,r in [(3.68,.075),(3.79,.119),(4.0,.268)]])
  tube(book,ly,'FAC-L1','灯顶压片','metal',x,y,.282,4.,4.06,12)
 # split the H3 bicycle shelter into two shallow raised canopies with a visible gap, leaving the end bays open.
 k='BL-H3-E';x,y,X,Y=Z[k].bounds;module=data['shelter'];h=module['base_height'];rise=module['rise'];r=(X-x)*.223
 for cx in [x+(X-x)*.245,X-(X-x)*.245]:
  def pt(j,y0,offset=0):
   s=j/14*2-1;return (cx+r*s,y0,h+rise*(1-s*s)+offset)
  for j in range(14):
   book.emit('42 室外结构',k,'棚片 · 37f双排','silver',[pt(i,z)for i,z in ((j,y),(j+1,y),(j+1,Y),(j,Y))],[[0,1,2,3]])
  for yy in np.linspace(y+.22,Y-.22,12):
   for j in range(14):book.seg('42 室外结构',k,'弧架 · 38l 估计','silver',pt(j,yy,.049),pt(j+1,yy,.049),.075)
   book.seg('42 室外结构',k,'棚中柱','frame',(cx,yy,.01),pt(7,yy),.116)
   for side in [-1,1]:book.seg('42 室外结构',k,'分叉支臂','frame',(cx,yy,h-.52),pt(7+side*5,yy),.068)
  for j in (0,7,14):book.seg('42 室外结构',k,'纵向边框','silver',pt(j,y),pt(j,Y),.085)
def save():
 dump(D/'street_parts.json',dict(fences=['FAC-E0','FAC-E2'],parking=['SF-Park00','SF-Park01','SF-Park02'],lampfoot=[[x,51.7]for x in (94,115,136,157,177,192)]+[[196.9,y]for y in (18,67,96,117)],shelter=dict(base_height=2.59,rise=.35),evidence='37f 近景和38b/l/r/f 街景。东侧停车带有黄线、车挡、金属竖杆及波纹段。H3 车棚双列与弧架可辨。37与38为不同站，日期不明。',limits='栏杆间距、灯位、车位数量与弧架轴数按原片估计。中段格栅身份未知，未造 FAC-E1 门，也未赋通行。'),True)
if __name__=='__main__':save()

