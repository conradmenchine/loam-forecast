"""Pack every bike-legal path and track from the OpenStreetMap snapshot into build/out/trails_embed.js
(TRAILS_SINGLE and TRAILS_TRACK, the optional overlay). Paste the result over the same constants in index.html."""
import json,base64,math,gzip,os
HERE=os.path.dirname(os.path.abspath(__file__))
S,W=36.945,-122.235
j=json.load(gzip.open(os.path.join(HERE,'data','osm_trails.json.gz'),'rt',encoding='utf-8'))
def keep(t): return t.get('bicycle')!='no' and t.get('access') not in('private','no') and t.get('mtb')!='no'
def dp(pts,tol):
    if len(pts)<3: return pts
    keepi=[0,len(pts)-1]; st=[(0,len(pts)-1)]
    while st:
        a,b=st.pop(); ax,ay=pts[a]; bx,by=pts[b]; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy) or 1e-12; m=0;mi=-1
        for i in range(a+1,b):
            d=abs(dy*(pts[i][0]-ax)-dx*(pts[i][1]-ay))/L
            if d>m: m=d;mi=i
        if m>tol: keepi.append(mi); st+= [(a,mi),(mi,b)]
    return [pts[i] for i in sorted(keepi)]
def enc(ways):
    out=bytearray()
    def vi(v):
        v=(v<<1)^(v>>63)
        while True:
            b=v&127; v>>=7
            if v: out.append(b|128)
            else: out.append(b); break
    n=0
    for w in ways:
        pts=[(round((p['lat']-S)*1e5),round((p['lon']-W)*1.25e5)) for p in w['geometry']]   # ~1 m units both ways
        pts=dp(pts,2); pts=[p for i,p in enumerate(pts) if i==0 or p!=pts[i-1]]
        if len(pts)<2: continue
        vi(len(pts)); la=lo=0
        for a,b in pts: vi(a-la); vi(b-lo); la,lo=a,b
        n+=len(pts)
    return base64.b64encode(bytes(out)).decode(),n
ws=[w for w in j['elements'] if w.get('geometry') and keep(w.get('tags',{}))]
single=[w for w in ws if w['tags']['highway']!='track']; track=[w for w in ws if w['tags']['highway']=='track']
a,na=enc(single); b,nb=enc(track)
print(len(j['elements']),'ways fetched;',len(single),'singletrack',na,'pts;',len(track),'tracks',nb,'pts; bytes',len(a),len(b))
open(os.path.join(HERE,'out','trails_embed.js'),'w',encoding='utf-8').write(
'/* Trails: OpenStreetMap snapshot fetched from the Overpass API on 2026-12-21 (c) OpenStreetMap contributors, ODbL.\n   highway=path/cycleway/bridleway (singletrack) and highway=track (fire roads), leaving out ways tagged bicycle=no,\n   mtb=no or access=private/no. Each way: point count, then lat/lon steps of about 1 m, as zig-zag varints. */\n'
+'const TRAILS_SINGLE = "'+a+'";\nconst TRAILS_TRACK = "'+b+'";\n')
