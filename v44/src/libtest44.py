from actual44 import *
def sample(ver,lines=None):
 db=Saved(ver);p=db.area((-465,-78,-334,31),lambda t:t['id'].startswith('BL-E12')or t['id']=='E12-T'or isground(t))
 if not lines:lines=[((-450,-56.31),(-418,-56.31)),((-422,-58),(-422,-34)),((-419,-40.8),(-390,-40.8)),((-391.73,-42),(-391.73,18)),((-405,-19),(-346,-19)),((-361,-61),(-361,17))]
 for a,b in lines:
  n=int(np.linalg.norm(np.subtract(a,b))//1.9)+2;q=np.linspace(a,b,n)
  labels={};print(a,b)
  for x,y in q:
   ray=p.at(x,y);print(round(x if a[0]!=b[0]else y,1),','.join(str(z) for z,i,r in ray if -.2<=z<=28 and '扶'not in r and '种植'not in r)[:68])
if __name__=='__main__':sample(sys.argv[1])
