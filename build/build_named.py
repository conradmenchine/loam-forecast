"""Rebuild the named-trail list (const TRAILS) in ../index.html from the OpenStreetMap snapshot.
Add or change a trail in DEFS, then run:  python3 build/build_named.py"""
import json,math,gzip,os
HERE=os.path.dirname(os.path.abspath(__file__))
j=json.load(gzip.open(os.path.join(HERE,'data','osm_trails.json.gz'),'rt',encoding='utf-8'))
DEFS=[('Barking Dogs','Wilder Ranch',['Barking Dogs']),
 ('Jugs','Wilder Ranch',['Jugs']),
 ('Mailboxes','UCSC to Wilder',['Mailboxes','Red Mailbox','Red Mailbox | Mailboxes']),
 ('Enchanted Loop','Wilder Ranch',['Enchanted Loop Trail','Enchanted Loop']),
 ('Engelsman Loop','Wilder Ranch',['Engelsman Loop Trail']),
 ('Sweetness','UCSC upper campus',['Sweetness']),
 ('Magic Carpet','UCSC upper campus',['Upper Magic Carpet','Lower Magic Carpet']),
 ('Yukon','UCSC to Pogonip',['U-Con Trail']),
 ('Emma McCrary','Pogonip',['Emma McCrary Trail']),
 ('Chupacabra','UCSC upper campus',['Chupacabra']),
 # Dusty's is not named in OSM; this unnamed way was identified by a local rider.
 ("Dusty's",'Pogonip',[1587206484]),
 ('Sour Milk','Wilder Ranch',['Sour Milk']),
 ('D-Cups','Wilder Ranch',['D-Cups']),
 ('Roller Coaster','UCSC upper campus',['Roller Coaster']),
 ('Mushroom Hunter','UCSC upper campus',['Mushroom Hunter / 420']),
 ('Redneck Woman','Wilder Ranch',['Redneck Woman']),
 ('Bridgerton','Wilder Ranch',['Bridgerton']),
 ('Turbo','Wilder Ranch',['Turbo']),
 ('Upper Pipeline','UCSC upper campus',['Pipeline / Pipe Dream']),
 ('Lower Pipeline','UCSC to Pogonip',['Lower Pipeline / Pipe Dream']),
 # Cotoni-Coast Dairies is three stacked loops; one entry each so a bar never has to cover more than one loop.
 ('Cotoni Hawk Loop','Cotoni-Coast Dairies',['Káknu (Hawk) Trail Parking','Káknu (Hawk) Trail Bridge','Káknu (Hawk) Trail West','Káknu (Hawk) Trail','Káknu (Hawk) Trail East']),
 ('Cotoni Tree Loop','Cotoni-Coast Dairies',['Huyya (Tree) Trail East','Huyya (Tree) Trail West']),
 ('Cotoni Wildcat Loop','Cotoni-Coast Dairies',['Huyya (Tree) Toróma (Wildcat) Connector','Huyya-Toróma Bridge','Toróma (Wildcat) Trail North','Toróma (Wildcat) Trail North/Molino Reservoir Road','Toróma watis (Wildcat Trail South)'])]
m=lambda a,b: math.hypot((a[0]-b[0])*110950,(a[1]-b[1])*88900)
def dp(pts,tol):
    if len(pts)<3: return pts
    keep=[0,len(pts)-1]; st=[(0,len(pts)-1)]
    while st:
        a,b=st.pop(); A,Bp=pts[a],pts[b]; dx=(Bp[1]-A[1])*88900; dy=(Bp[0]-A[0])*110950; L=math.hypot(dx,dy) or 1e-9; mx=0; mi=-1
        for i in range(a+1,b):
            d=abs(dy*(pts[i][1]-A[1])*88900-dx*(pts[i][0]-A[0])*110950)/L
            if d>mx: mx=d; mi=i
        if mx>tol: keep.append(mi); st+=[(a,mi),(mi,b)]
    return [pts[i] for i in sorted(keep)]
out=[]
for name,area,osm in DEFS:
    ws=[w for w in j['elements'] if w.get('tags',{}).get('name') in osm or w['id'] in osm]; guess=False
    closed=sorted({f"{k}={w['tags'][k]}" for w in ws for k in('bicycle','access') if w['tags'].get(k)=='no'})
    segs=[[(p['lat'],p['lon']) for p in w['geometry']] for w in ws]
    segs.sort(key=lambda s:-sum(m(a,b) for a,b in zip(s,s[1:])))
    chain=segs.pop(0); gaps=[]
    while segs:
        best=None
        for i,s in enumerate(segs):
            for end,(pt,rev,front) in enumerate([(s[0],False,False),(s[-1],True,False),(s[-1],False,True),(s[0],True,True)]):
                d=m(chain[0] if front else chain[-1],pt)
                if best is None or d<best[0]: best=(d,i,rev,front)
        d,i,rev,front=best
        if d>150: print('   dropping',len(segs),'detached piece(s), nearest',round(d),'m away'); break
        s=segs.pop(i); s=s[::-1] if rev else s; gaps.append(round(d))
        chain = s+chain if front else chain+s
    cum=[0]
    for a,b in zip(chain,chain[1:]): cum.append(cum[-1]+m(a,b))
    L=cum[-1]; n=max(10,min(20,round(L/110))); pts=[]
    for k in range(n):
        t=(k+.5)/n*L; i=max(i for i in range(len(cum)) if cum[i]<=t); i=min(i,len(chain)-2); f=(t-cum[i])/max(cum[i+1]-cum[i],1e-9)
        pts.append([round(chain[i][0]+f*(chain[i+1][0]-chain[i][0]),5),round(chain[i][1]+f*(chain[i+1][1]-chain[i][1]),5)])
    if m(chain[0],chain[-1])<5 and len(chain)>4:   # a closed loop: simplify each half, or the whole thing collapses to its start point
        h=len(chain)//2; simp=dp(chain[:h+1],3)+dp(chain[h:],3)[1:]
    else: simp=dp(chain,3)
    line=[[round(a,5),round(b,5)] for a,b in simp]
    print(f"{name:16} ways={len(ws):2} length={L/1000:.2f} km samples={n} line pts={len(line)} joins(m)={gaps} closed tags={closed}")
    out.append(dict(name=name,area=area,km=round(L/1000,1),closed=bool(closed),guess=guess,pts=pts,line=line))
js='/* Named trails: geometry from the OpenStreetMap snapshot (c) OpenStreetMap contributors. pts = sample points about every 110 m\n   along the trail (10 to 20 per trail), line = the trail itself for drawing. closed = OSM tags some of it bicycle=no or access=no. */\nconst TRAILS = '+json.dumps(out,separators=(',',':')).replace('},{"name"','},\n {"name"')+';\n'
page=os.path.join(HERE,'..','index.html'); h=open(page,encoding='utf-8').read()
a=h.index('/* Named trails:'); b=h.index('];\n',h.index('const TRAILS = ',a))+3
open(page,'w',encoding='utf-8').write(h[:a]+js+h[b:]); print('wrote',len(out),'trails,',len(js),'bytes, into index.html')
