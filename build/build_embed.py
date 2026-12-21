import json,re,base64,math,sys
from PIL import Image
import os
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(HERE,'data','')
B=dict(S=36.945,N=37.135,W=-122.235,E=-122.02); NX,NY=240,264
lonOf=lambda ix:B['W']+(ix+.5)*(B['E']-B['W'])/NX
latOf=lambda iy:B['N']-(iy+.5)*(B['N']-B['S'])/NY
f=lambda v: None if v is None else float(v)
mu=json.load(open(D+'mu.json'))[1:];co=json.load(open(D+'co.json'))[1:];hz=json.load(open(D+'hz.json'))[1:];rs=json.load(open(D+'rs.json'))[1:];tx=json.load(open(D+'tx.json'))[1:]
maj={}
for r in co:
    if r[4]=='Yes': maj.setdefault(r[0],[]).append(r)
hzc={}
for r in hz: hzc.setdefault(r[0],[]).append(r)
rsc={}
for r in rs:
    if r[2] is not None: rsc[r[0]]=min(rsc.get(r[0],(999,'')),(float(r[2]),r[1]))
txc={r[0]:r[2] for r in tx}
SAND=dict(fc=10,wp=4,sat=35,ks=92,cl=2,sa=92); LOAM=dict(fc=27,wp=13,sat=40,ks=9,cl=20,sa=42)
def comp_props(c):
    hs=[h for h in hzc.get(c[1],[]) if h[2] is not None and not ((f(h[7]) or 0)>20 or (h[1] or '').startswith('O'))]
    hs=[h for h in hs if h[10] is not None or h[8] is not None or h[11] is not None]
    if not hs: return None
    h0=hs[0]; top=float(h0[2]); texture=None
    for h in hzc.get(c[1],[]):
        pass
    cl=f(h0[6]); sa=f(h0[4]); dflt=SAND if (sa or 0)>80 else LOAM
    wp=f(h0[9]) or dflt['wp']; fc=f(h0[8]) or (wp+ (6 if dflt is SAND else 12)); sat=f(h0[10]) or dflt['sat']; ks=f(h0[11]) or dflt['ks']
    rd,rk=rsc.get(c[1],(0,''))
    lim=min(rd if rd else 999, top+66)
    # subsoil: below the 6 cm surface layer down to the restriction (or 60 cm)
    w=0;fc2=0;sat2=0;ksm=ks
    for h in hs:
        a=max(float(h[2]),top+6); b=min(float(h[3]),lim)
        if h[11] is not None and float(h[2])<(rd if rd else 100): ksm=min(ksm,float(h[11]))
        if b<=a or h[8] is None or h[10] is None: continue
        w+=b-a; fc2+=(b-a)*float(h[8]); sat2+=(b-a)*float(h[10])
    if w>0: fc2/=w; sat2/=w
    else: fc2,sat2=fc,sat
    dr=c[6] or ''
    if 'oorly' in dr and 'omewhat' not in dr: ksm=min(ksm,.5)
    return dict(cl=cl if cl is not None else dflt['cl'],sa=sa if sa is not None else dflt['sa'],fc=fc,wp=wp,sat=sat,ks=ks,fc2=fc2,sat2=sat2,ksm=ksm,rd=rd,rk=rk)
def tidy_name(muname):
    n=re.split(r',\s*(?:warm|moist|thick surface|\d|MLRA)',muname)[0]
    n=re.sub(r'\s+\d+ to \d+ percent.*$','',n)
    return n.replace('-','–') if 'complex' in n else n
entries=[]; index={}; mu2idx={}
def add(e):
    k=json.dumps(e,sort_keys=True)
    if k not in index: index[k]=len(entries); entries.append(e)
    return index[k]
add(dict(n='Unsurveyed ground',dr='',tx='',cl=20,sa=42,fc=27,wp=13,sat=40,ks=9,fc2=28,sat2=40,ksm=3,rd=0,rk='',gen=1))
for m in mu:
    mukey,musym,muname=m[0],m[1],m[2]; cs=maj.get(mukey,[])
    props=[(float(c[3] or 0),comp_props(c),c) for c in cs]; props=[p for p in props if p[1]]
    name=tidy_name(muname)
    if not props:
        if re.search(r'Beach|Dune|Riverwash',muname): e=dict(n=name,dr='Excessively drained',tx='Sand',cl=1,sa=95,fc=9,wp=3,sat=36,ks=150,fc2=9,sat2=36,ksm=150,rd=0,rk='',gen=1)
        else: e=dict(entries[0]); e['n']=name
        mu2idx[mukey]=add(e); continue
    W=sum(p[0] for p in props); avg=lambda k: sum(p[0]*p[1][k] for p in props)/W; gavg=lambda k: math.exp(sum(p[0]*math.log(max(p[1][k],.01)) for p in props)/W)
    dom=max(props,key=lambda p:p[0]); c=dom[2]
    rds=[p for p in props if p[1]['rd']]
    e=dict(n=name,dr=c[6] or '',tx=txc.get(c[1]) or '',cl=round(avg('cl'),1),sa=round(avg('sa'),1),fc=round(avg('fc'),1),wp=round(avg('wp'),1),sat=round(avg('sat'),1),
           ks=round(gavg('ks'),2),fc2=round(avg('fc2'),1),sat2=round(avg('sat2'),1),ksm=round(gavg('ksm'),3),
           rd=round(min(p[1]['rd'] for p in rds)) if len(rds)==len(props) else 0, rk=(dom[1]['rk'] if dom[1]['rd'] else ''))
    if e['tx'].startswith('Slightly decomposed'): e['tx']=''
    mu2idx[mukey]=add(e)
print(len(entries),'soil entries from',len(mu),'map units')
# ---- rasterize polygons (even-odd scanline at cell centres)
grid=[0]*(NX*NY)
polys=json.load(open(D+'polys.json'))[1:]
ringre=re.compile(r'\(([^()]+)\)')
dx=(B['E']-B['W'])/NX; dy=(B['N']-B['S'])/NY
for mukey,_,wkt in polys:
    idx=mu2idx[mukey]; rows={}
    for ring in ringre.findall(wkt):
        pts=[tuple(map(float,p.split()[:2])) for p in ring.split(',')]
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
            if y1==y2: continue
            ylo,yhi=(y1,y2) if y1<y2 else (y2,y1)
            # rows whose centre lat in [ylo,yhi)
            i0=max(0,int(math.ceil((B['N']-yhi)/dy-.5))); i1=min(NY-1,int(math.floor((B['N']-ylo)/dy-.5)))
            for iy in range(i0,i1+1):
                lat=latOf(iy)
                if ylo<=lat<yhi: rows.setdefault(iy,[]).append(x1+(lat-y1)*(x2-x1)/(y2-y1))
    for iy,xs in rows.items():
        xs.sort()
        for a,b in zip(xs[0::2],xs[1::2]):
            j0=max(0,int(math.ceil((a-B['W'])/dx-.5))); j1=min(NX-1,int(math.floor((b-B['W'])/dx-.5)))
            for ix in range(j0,j1+1): grid[iy*NX+ix]=idx
from collections import Counter
cnt=Counter(grid); print('cells unassigned',cnt[0],'of',NX*NY)
for i,n in cnt.most_common(14): print('  ',n,entries[i]['n'],'|',entries[i]['tx'],entries[i]['dr'])
# ---- canopy: 3x3 mean of 30 m NLCD tree canopy cover 2021
im=Image.open(D+'tcc.tif'); px=list(im.getdata()); W_,H_=im.size; assert (W_,H_)==(NX*3,NY*3)
can=[0]*(NX*NY); nod=0
for iy in range(NY):
    for ix in range(NX):
        s=n=0
        for a in range(3):
            for b in range(3):
                v=px[(iy*3+a)*W_+ix*3+b]
                if v<=100: s+=v; n+=1
        if n: can[iy*NX+ix]=s/n
        else: nod+=1
print('canopy nodata cells',nod,'mean canopy where soil mapped %.1f'%(sum(c for c,g in zip(can,grid) if g)/max(1,sum(1 for g in grid if g))))
print('nodata canopy but soil mapped:',sum(1 for iy in range(NY) for ix in range(NX) if grid[iy*NX+ix] and all(px[(iy*3+a)*W_+ix*3+b]>100 for a in range(3) for b in range(3))))
# ---- encode
rle=bytearray(); i=0
while i<len(grid):
    j=i
    while j<len(grid) and grid[j]==grid[i] and j-i<255: j+=1
    rle+=bytes([j-i,grid[i]]); i=j
q=[min(15,round(c/100*15)) for c in can]; cb=bytes((q[k]<<4)|q[k+1] for k in range(0,len(q),2))
out='/* Soil: USDA NRCS SSURGO, survey area CA087, fetched from Soil Data Access '+'2026-12-21'+'. One entry per distinct map-unit soil; numbers are SSURGO representative values\n   (cl/sa = clay/sand %, fc/wp/sat = water content at 1/3 bar, 15 bar and saturation in % by volume for the surface horizon, fc2/sat2 the same for the subsoil,\n   ks = surface Ksat and ksm = least-permeable layer Ksat in um/s, rd/rk = depth (cm) and kind of restrictive layer). */\n'
out+='const SOILS = '+json.dumps(entries,separators=(',',':'),ensure_ascii=False).replace('},{','},\n {')+';\n'
out+='/* soil index per 80 m cell, run-length encoded (count, index) */\nconst SOIL_RLE = "'+base64.b64encode(bytes(rle)).decode()+'";\n'
out+='/* NLCD 2021 tree canopy cover (USFS), 30 m averaged to the 80 m grid, 4 bits per cell */\nconst CANOPY_B64 = "'+base64.b64encode(cb).decode()+'";\n'
open(os.path.join(HERE,'out','soil_embed.js'),'w',encoding='utf-8').write(out)
print('embed bytes',len(out),'rle',len(rle),'canopy',len(cb))
json.dump(dict(grid=grid,can=can),open(D+'grids.json','w'))
