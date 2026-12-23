"""Fine terrain along a trail, from the USGS 3DEP elevation service (public domain) at about 3 m.
Used by build_named.py. Downloads are cached in build/data/dem/ and are not committed."""
import json,math,os,hashlib
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,'data','dem')
URL='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
MARGIN=450      # metres of ground kept around the trail, so the slopes that drain onto it are inside the window
CELL=3.0        # target cell size, metres
MAXPX=1400

def utm(lat,lon,zone=10):
    """NAD83 / UTM zone 10N (EPSG:26910), metres."""
    a=6378137.0; f=1/298.257222101; k0=.9996; e2=f*(2-f); ep2=e2/(1-e2)
    lon0=math.radians(-183+6*zone); phi=math.radians(lat); lam=math.radians(lon)
    N=a/math.sqrt(1-e2*math.sin(phi)**2); T=math.tan(phi)**2; C=ep2*math.cos(phi)**2; A=(lam-lon0)*math.cos(phi)
    M=a*((1-e2/4-3*e2**2/64-5*e2**3/256)*phi-(3*e2/8+3*e2**2/32+45*e2**3/1024)*math.sin(2*phi)+(15*e2**2/256+45*e2**3/1024)*math.sin(4*phi)-(35*e2**3/3072)*math.sin(6*phi))
    x=k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*ep2)*A**5/120)+500000
    y=k0*(M+N*math.tan(phi)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*ep2)*A**6/720))
    return x,y

def fetch(xmin,ymin,xmax,ymax):
    """Elevation raster for a UTM box. Returns dict(W,H,z,cs,x0,y1)."""
    import requests
    cs=max(CELL,(xmax-xmin)/MAXPX,(ymax-ymin)/MAXPX); W=round((xmax-xmin)/cs); H=round((ymax-ymin)/cs)
    xmax=xmin+W*cs; ymax=ymin+H*cs
    key=hashlib.sha1(('%.0f,%.0f,%d,%d,%.3f'%(xmin,ymin,W,H,cs)).encode()).hexdigest()[:16]
    os.makedirs(CACHE,exist_ok=True); tif=os.path.join(CACHE,key+'.tif')
    if not os.path.exists(tif):
        import time
        for wait in (5,15,40,90,None):          # the service often answers 502 or times out for a moment
            try:
                r=requests.get(URL,params={'bbox':'%f,%f,%f,%f'%(xmin,ymin,xmax,ymax),'bboxSR':26910,'imageSR':26910,'size':'%d,%d'%(W,H),'format':'tiff',
                    'pixelType':'F32','interpolation':'RSP_BilinearInterpolation','f':'image'},headers={'User-Agent':'trail-terrain-build/1.0'},timeout=180)
                r.raise_for_status()
                if not r.headers.get('content-type','').startswith('image/tiff'): raise RuntimeError('elevation service did not return an image: '+r.text[:200])
                break
            except Exception as e:
                if wait is None: raise
                print('   elevation download failed (%s), retrying in %d s'%(str(e)[:60],wait)); time.sleep(wait)
        open(tif,'wb').write(r.content)
    im=Image.open(tif)
    if im.size!=(W,H): raise RuntimeError('unexpected raster size %s'%(im.size,))
    return dict(W=W,H=H,z=list(im.getdata()),cs=cs,x0=xmin,y1=ymax)

def analyse(D):
    """Adds slope (degrees) and upslope drainage area (cells) by multiple-flow-direction routing, highest cell first."""
    W,H,z,cs=D['W'],D['H'],D['z'],D['cs']; n=W*H; slope=[0.0]*n
    for y in range(1,H-1):
        for x in range(1,W-1):
            i=y*W+x
            dx=((z[i-W+1]+2*z[i+1]+z[i+W+1])-(z[i-W-1]+2*z[i-1]+z[i+W-1]))/(8*cs)
            dy=((z[i-W-1]+2*z[i-W]+z[i-W+1])-(z[i+W-1]+2*z[i+W]+z[i+W+1]))/(8*cs)
            slope[i]=math.degrees(math.atan(math.hypot(dx,dy)))
    acc=[1.0]*n; nb=[(-W-1,1.414),(-W,1),(-W+1,1.414),(-1,1),(1,1),(W-1,1.414),(W,1),(W+1,1.414)]
    for i in sorted(range(n),key=lambda i:-z[i]):
        y,x=divmod(i,W)
        if x==0 or y==0 or x==W-1 or y==H-1: continue
        ws=[]; tot=0; zi=z[i]
        for o,d in nb:
            dz=zi-z[i+o]
            if dz>0: w=(dz/d)**1.1; ws.append((i+o,w)); tot+=w
        if tot>0:
            a=acc[i]/tot
            for j,w in ws: acc[j]+=a*w
    D['slope']=slope; D['acc']=acc; return D

def bil(D,arr,fx,fy):
    W=D['W']; x0=int(fx); y0=int(fy); tx=fx-x0; ty=fy-y0; i=y0*W+x0
    return arr[i]*(1-tx)*(1-ty)+arr[i+1]*tx*(1-ty)+arr[i+W]*(1-tx)*ty+arr[i+W+1]*tx*ty

def suns(lat,dec=-23.44):
    """Sun directions (east, north, up) through the shortest day, every 20 minutes."""
    phi=math.radians(lat); de=math.radians(dec); out=[]
    for k in range(-36,37):
        h=math.radians(k*5.0); up=math.sin(phi)*math.sin(de)+math.cos(phi)*math.cos(de)*math.cos(h)
        if up>0.03: out.append((-math.cos(de)*math.sin(h), math.cos(phi)*math.sin(de)-math.sin(phi)*math.cos(de)*math.cos(h), up))
    return out

def sunhours(D,fx,fy,S):
    """Hours of direct sun on the shortest day, after shadows cast by the surrounding ground (trees not included)."""
    W,H,z,cs=D['W'],D['H'],D['z'],D['cs']; z0=bil(D,z,fx,fy)+1.0; lit=0
    for e,nn,u in S:
        hz=math.hypot(e,nn); ok=True; d=cs*2
        while d<900:
            x=fx+e/hz*d/cs; y=fy-nn/hz*d/cs
            if x<1 or y<1 or x>W-2 or y>H-2: break
            if bil(D,z,x,y)>z0+u/hz*d: ok=False; break
            d*=1.25
        lit+=ok
    return lit/3.0

def profile(chain,step=5.0):
    """Samples every `step` metres along a (lat,lon) chain: distance, elevation, hillside slope, upslope area in m2, sun hours.
    Upslope area is the largest within one cell of the mapped line, since mapped trails are a few metres off."""
    P=[utm(*p) for p in chain]; xs=[p[0] for p in P]; ys=[p[1] for p in P]
    D=analyse(fetch(min(xs)-MARGIN,min(ys)-MARGIN,max(xs)+MARGIN,max(ys)+MARGIN))
    W,H,cs=D['W'],D['H'],D['cs']; S=suns(chain[0][0]); out=[]; dist=0; carry=0; pts=[P[0]]
    for (x0,y0),(x1,y1) in zip(P,P[1:]):
        L=math.hypot(x1-x0,y1-y0)
        if L<=0: continue
        d=step-carry
        while d<=L: pts.append((x0+(x1-x0)*d/L,y0+(y1-y0)*d/L)); d+=step
        carry=L-(d-step)
    for k,(x,y) in enumerate(pts):
        fx=(x-D['x0'])/cs; fy=(D['y1']-y)/cs; ix=int(round(fx)); iy=int(round(fy))
        up=max(D['acc'][(iy+dy)*W+ix+dx] for dy in(-1,0,1) for dx in(-1,0,1))*cs*cs
        out.append(dict(d=k*step,z=bil(D,D['z'],fx,fy),sl=bil(D,D['slope'],fx,fy),up=up,sun=sunhours(D,fx,fy,S)))
    return out
