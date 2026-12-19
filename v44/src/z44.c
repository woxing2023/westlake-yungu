#include <math.h>
#include <stdint.h>
#ifdef _WIN32
__declspec(dllexport)
#endif
void raster(const float *v,const int32_t *f,int n,double x0,double y0,double sc,int w,int h,float* depth,int16_t* hit,int16_t label){
 for(int j=0;j<n;j++){
  const float *a=v+3*f[3*j],*b=v+3*f[3*j+1],*c=v+3*f[3*j+2];
  double x=(a[0]-x0)*sc-.5,y=(y0-a[1])*sc-.5;
  double X=(b[0]-a[0])*sc,Y=(a[1]-b[1])*sc,U=(c[0]-a[0])*sc,V=(a[1]-c[1])*sc;
  double det=X*V-Y*U;if(fabs(det)<1.e-10)continue;
  int l=fmax(0,ceil(x+fmin(0,fmin(X,U)))),r=fmin(w-1,floor(x+fmax(0,fmax(X,U))));
  int t=fmax(0,ceil(y+fmin(0,fmin(Y,V)))),s=fmin(h-1,floor(y+fmax(0,fmax(Y,V))));
  for(int row=t;row<=s;row++)for(int col=l;col<=r;col++){
   double u=((col-x)*V-(row-y)*U)/det,p=(X*(row-y)-Y*(col-x))/det;
   if(u<-.000001||p<-.000001||u+p>1.000001)continue;
   float z=a[2]+u*(b[2]-a[2])+p*(c[2]-a[2]);int k=row*w+col;
   if(z>depth[k]){depth[k]=z;hit[k]=label;}
  }
 }
}
