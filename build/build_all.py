"""Write ../all-trails.js: every path and track in the OpenStreetMap snapshot, with its name, way id and access tags.
index.html loads it only when "Every mapped trail" is ticked, as a way to browse candidates for the named-trail list.
Run:  python3 build/build_all.py"""
import json,math,gzip,os
HERE=os.path.dirname(os.path.abspath(__file__))
j=json.load(gzip.open(os.path.join(HERE,'data','osm_trails.json.gz'),'rt',encoding='utf-8'))
def dp(pts,tol):
    if len(pts)<3: return pts
    keep=[0,len(pts)-1]; st=[(0,len(pts)-1)]
    while st:
        a,b=st.pop(); A,B=pts[a],pts[b]; dx=(B[1]-A[1])*88900; dy=(B[0]-A[0])*110950; L=math.hypot(dx,dy) or 1e-9; mx=0; mi=-1
        for i in range(a+1,b):
            d=abs(dy*(pts[i][1]-A[1])*88900-dx*(pts[i][0]-A[0])*110950)/L
            if d>mx: mx=d; mi=i
        if mx>tol: keep.append(mi); st+=[(a,mi),(mi,b)]
    return [pts[i] for i in sorted(keep)]
out=[]; npts=0
for e in j['elements']:
    g=[(p['lat'],p['lon']) for p in e.get('geometry',[])]
    if len(g)<2: continue
    t=e.get('tags',{}); L=sum(math.hypot((a[0]-b[0])*110950,(a[1]-b[1])*88900) for a,b in zip(g,g[1:]))
    s=dp(g,2); npts+=len(s); flat=[]; pa=po=0
    for la,lo in s:                                   # 1e-5 degree integers, each a step from the one before
        a,o=round(la*1e5),round(lo*1e5); flat+= [a-pa,o-po]; pa,po=a,o
    tags=' '.join(f'{k}={t[k]}' for k in ('access','bicycle','mtb:scale','surface','oneway','alt_name','loc_name') if k in t)
    out.append([t.get('name',''),e['id'],0 if t.get('highway')=='path' else 1,round(L),tags,flat])
js='/* Every path and track in the map box from OpenStreetMap (c) OpenStreetMap contributors, ODbL.\n   Each row: [name, way id, 0 path / 1 track, metres, tags, coordinates as 1e-5 degree steps]. Built by build/build_all.py. */\nwindow.ALL_TRAILS='+json.dumps(out,separators=(',',':'),ensure_ascii=False)+';\n'
open(os.path.join(HERE,'..','all-trails.js'),'w',encoding='utf-8').write(js)
print(len(out),'ways,',sum(1 for r in out if r[0]),'named,',len({r[0] for r in out if r[0]}),'distinct names,',npts,'points,',len(js),'bytes')
