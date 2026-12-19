"""Contact sheets of unretouched recorded frames and first-party site records. No reconstructed background."""
from core import *
R=read('evidence/index.json');Q=Path('对照');Q.mkdir(exist_ok=True)
color='#152e36';quiet='#46606a';lime='#006f6b';paper='#f5f5f1'
def frame(tag):
 if tag.startswith('#'):return R[tag[1:]]['file']
 return 'images/'+tag+'.png'
def paste(im,k,x,y,w,h):
 f=frame(k);a=Image.open(f).convert('RGB')
 scale=min(w/a.width,h/a.height);size=[round(a.width*scale),round(a.height*scale)];a=a.resize(size,Image.Resampling.LANCZOS)
 im.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2))
def tx(d,x,y,t,s=20,ink=color,bold=False,mx=None):
 while mx and d.textlength(t,font=font(s,bold))>mx and s>13:s-=1
 d.text((x,y),t,font=font(s,bold),fill=ink,anchor='lt')
def sheet(name,title,caption,grid,foot):
 w=542;h=329;left=34;gap=14;row=h+69;out=Image.new('RGB',(left*2+4*w+3*gap,158+row*len(grid)+50),paper);d=ImageDraw.Draw(out)
 tx(d,34,23,title,40,color,True);tx(d,35,83,caption,22,quiet)
 index={}
 for j,(key,sub,his,case,evi,real)in enumerate(grid):
  y=120+j*row;tx(d,35,y,key+'     '+sub,22,color,True)
  head=his.split('_')[0];hdr='历史  /  '+dict(Studio='V37.1',V38='V38',V44='阶段稿').get(head,head)
  frames=[his,'V43_'+case,'V44_'+case,'#'+evi];index[case]=[frame(t)for t in frames]
  for i,(k,label)in enumerate(zip(frames,[hdr+'    '+his.split('_',1)[-1], 'V43 Final    /    '+case,'V44    /    '+case,real])):
   x=left+i*(w+gap);yy=y+34;d.rectangle((x,yy,x+w,yy+h),fill='#e0e5e2');paste(out,k,x,yy,w,h)
   tx(d,x+1,yy+h+5,label,18,lime if i==2 else quiet,i==2,w)
 y=out.height-55;d.line((left,y-9,out.width-left,y-9),fill='#c6d2ce',width=1)
 tx(d,left,y+5,foot,19,quiet,False,out.width-left*2)
 out.save(Q/(name+'.jpg'),quality=94,subsampling=0)
 return index
def run():
 ledger={}
 def mk(name,*args):ledger[name]=sheet(name,*args)
 mk('01_北中洲','北河中洲   /   双汊长桥与分层红径','V43 两版都只有隐藏标记。V44 沿新轴恢复梁体、桥墩、石栏、分带铺装和桥上树池。南侧小岛窄桥另列为 25。',[
 ('18   北门中轴','从北园看向图书中心。近岸、岛和远岸分开建模。','Studio_B18N','B18N','66-bridge','66 站   /   under66，朝图书中心'),
 ('18   中洲下层','红径经过桥底。上一版岸上两端仍有灰色落点，水上断开。','Studio_B18Run','B18Run','66-steps','66 站   /   俯看树池、两汊和岛上红径'),
 ('17   北侧曲桥','弯桥及支座按现状轴线落位，红径在下层继续。','Studio_B17E','B17E','66-park','66 站   /   mid66，北曲桥与园路')], 'V43 和 V44 使用同一相机。V37.1 按局部锚点平移，位置误差保留。实景为另站参照。桥面纵坡、墩位和下穿净高均属估计。')
 mk('02_体育科研及西桥','东区与西桥   /   绕桥检查承托和栏杆','体育馆邻近桥分开复核。保留原件可见的特殊构造，旧岸线与路面未随桥导回。',[
 ('11   H4 以南白肋桥','原白肋、斜腹杆、五道金属栏和 V38 梁底与支座。','Studio_B11A','B11A','06-arch','06 站   /   书院南侧白拱与红径'),
 ('12   体育中心东侧斜桥','侧向人行挑板、银色栏片与横向承托。外缘引段仍需核。','V38_B12East','B12East','sat-12','2025-02-24   /   原片，斜桥与南端弯道'),
 ('13   体育馆北路西端','重配旧车行桥，回收梁台、两侧铺装、护栏及标线。','V38_B13R','B13R','27-e','27 站   /   向对岸科研楼看桥'),
 ('19   西侧阶桁桥','中央踏步上升，两侧另有连续通道。','Studio_B19Side','B19Side','06-truss','06 站   /   桁架、河岸与台阶')], '渲染均从真实工程读取。V38 为局部工程，边界以外没有周边环境。最右列用来核对形制，未按照片扭曲模型。')
 mk('03_图书中心','图书中心   /   外台、贴墙梯及三层转折','沿相同视线检查落脚处与楼层承托。贴墙梯从二层平台向东，三层左转向北入楼。',[
 ('西南到达','分段承托、平行植台与玻璃侧栏。','Studio_LibSW','LibSW','06-lib','06 站   /   航拍南立面，非人视'),
 ('二至三层','可见三跑斜段、中间平台及贴墙关系。','Studio_E12_narrow_stair_south','E12_narrow_stair_south','lib_47','存档立面   /   lib_47，体量与外梯层次'),
 ('三层左转','原来直面玻璃墙的部位改成承托平台、退入开口和局部内梯。','Studio_LibTurn','LibTurn','lib_006','存档平面   /   lib_006，实际转折沿用现场校正'),
 ('东门到达','真实门洞、玻璃门组、铺装分带。模型入口较暗，上层绿化仍不够。','Studio_LibFront','LibFront','47','47 站   /   拍摄方向近似，非标定相机'),
 ('北观水台','上层花境、两翼坐阶、中央下行与西折平台。','Studio_Quay','Quay','66-steps','66 站   /   馆北坐阶及临水转台')], '真实各层截面见 checks/V44/sections.png。V37.1 的错位和高程未照搬。坐阶数量、室内构造和平台标高不作实测。')
 mk('04_两院草坪','H3 与 H4   /   还原夹在两块铺装之间的长草坪','西侧小草坪独立开孔，有石框与座缘。橙墙、斜屋面、内庭草地与黄院坪分别保留。',[
 ('西前场','V38 留有绿槽。V43 合并成大块硬铺，V44 恢复独立草皮和石框。','V38_HWest','HWest','sat-grass','Vantor 2025-02-24   /   u3735–3980，v1852–2017'),
 ('人视','座缘与铺装分带，沿边缘向东看。','V38_Heye','Heye','37','37 站   /   两院与坡顶，另一侧俯视'),
 ('另一侧','黄框院落及低廊。东端影下窄带仅作推断。','V38_Hcourt','Hcourt','sat-H4','2025-02-24   /   书院组团原片')], '草坪面积来自像素换算，非现场测量。绿槽外框、座高和石带均可调整。旧斑马线及字墙没有足够定位依据，未照搬。')
 mk('05_地面','地面   /   路口、标线和门前街道','地物类别落实到相邻面。斑马线位于车行面，两侧红色落点与边石分开。',[
 ('体育馆北路','按当前边界转接旧街道三臂口。过街端部精确宽度暂定。','Studio_SportJct','SportJct','27-e','27 站   /   水岸和体育侧路'),
 ('过街','保留沥青层、两端降缘与断开的黄虚线。','Studio_SportEdge','SportEdge','sat-bridge','2025-02-24   /   施工期桥面，不能单凭此图定漆线'),
 ('图书中心南街','恢复道路边缘、路缘石与局部虚线。','Studio_MainRoad','MainRoad','06-lib','06 站   /   西南起步及沿街界面'),
 ('图书中心东短径','原片可辨的约两米宽横穿石径，根点让开路面。','Studio_ShortPath','ShortPath','sat-path','2025-02-24   /   u2226–2361，v1761–1832')], 'V37.1 机位按近邻地物平移，局部遮挡仍保留。影像日期未知处详见 evidence/index.json。园路端部、薄边和校界附近仍有待核区。')
 dump(K/'comparisons44.json',ledger,True)
def overview():
 rows=[('B18N','北中洲双汊桥','01'),('LibSW','图书中心西南外梯','02'),('HWest','书院两广场之间','03'),('SportJct','体育馆北路交会口','04')]
 w=646;h=388;im=Image.new('RGB',(2*w+72,128+len(rows)*(h+49)),paper);d=ImageDraw.Draw(im)
 tx(d,28,25,'云谷校区    /    四处实际工程对照',35,color,True);tx(d,28,82,'V43  Final',24,quiet,True);tx(d,w+44,82,'V44    完整工程',24,lime,True)
 for i,(case,name,no)in enumerate(rows):
  y=124+i*(h+49)
  for j,ver in enumerate(['V43','V44']):paste(im,ver+'_'+case,28+(w+16)*j,y,w,h)
  tx(d,28,y+h+8,no+'    '+name,19,color,True);tx(d,w+45,y+h+8,case+'    /    同机位重开渲染',18,quiet)
 im.save(Q/'00_四处实物.jpg',quality=95,subsampling=0)
def ortho():
 ver=K/'V44';im=Image.new('RGB',(1920,1398),paper);d=ImageDraw.Draw(im)
 tx(d,32,29,'实际保存件    /    上下层分读',36,color,True)
 tx(d,34,91,'北向上。黑边取母数据桥面，黄色取保存网格，紫色只标西界候选。下图按三角面高度和显示材质投影，未绘制树冠。',22,quiet)
 heads=['V43   工程上层','V44   工程上层','V44   去桥的地面层']
 for i,label in enumerate(heads):tx(d,34+i*621,145,label,22,color,True)
 src=[Image.open(K/'V43_Final/ortho.png'),Image.open(ver/'ortho.png'),Image.open(ver/'lower.png')]
 for r,(label,x,y,X,Y)in enumerate([('18    中洲长桥',-471,15,-167,187),('17    北曲桥',-234,-3,-25,113),('11  ·  12  ·  13    体育、科研岸线',-58,-221,223,-72)]):
  yy=183+r*393
  for j,u in enumerate(src):
   im1=u.crop((round((x+828)*4),round((351-Y)*4),round((X+828)*4),round((351-y)*4)))
   im1=im1.resize((600,round(600*(Y-y)/(X-x))),Image.Resampling.NEAREST);im.paste(im1,(34+j*621,yy))
  tx(d,35,yy+346,label,22,color,True);tx(d,655,yy+346,'东西宽度约 '+str(X-x)+' 米',20,quiet)
 tx(d,35,1365,'灰蓝为其他构件，红色为红径，青色为水。投影不证明高差或可通行。查看 bridges.json 的分层与实际端点结果。',17,quiet)
 im.save(Q/'06_正射分层.png')
if __name__=='__main__':run();overview();ortho()
