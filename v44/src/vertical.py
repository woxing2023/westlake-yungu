from core import *
def radial(center,ri,ro,a,b,step=.6):
 t=np.radians(np.linspace(a,b,int((b-a)/step)+2))
 z=np.stack((np.cos(t),-np.sin(t)),axis=1)
 return Polygon(np.vstack([center+ro*z,center+ri*z[::-1]]))
