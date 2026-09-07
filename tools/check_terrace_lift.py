import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import detail_tower as t
class Builder:
 def __init__(self):self.LEAF_DETAIL=[1];self.BATCHES={}
 def tree(self,*args):
  v=[[1,0,2],[1,2,2],[2,2,2],[2,0,2]]
  self.BATCHES['leaves']={'vertices':v+v[::-1]}
b=Builder();t._terrace_tree(b,1,2,27.7,.5)
a=np.asarray(b.BATCHES['leaves']['vertices']);assert np.allclose(a[:,1],[28.13,30.13,30.13,28.13,28.13,30.13,30.13,28.13])
assert np.allclose(a[:4],a[4:][::-1]);print('Aliased front/back leaf vertices receive one terrace elevation; passed')
