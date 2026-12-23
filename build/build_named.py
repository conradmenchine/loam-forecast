"""Rebuild the named-trail list (const TRAILS) in ../index.html from the OpenStreetMap snapshot.
Add or change a trail in DEFS, then run:  python3 build/build_named.py
A DEFS entry is (display name, area, [OSM way names or ids]) with an optional fourth item ((lat,lon),'N' or 'S')
that keeps only the part of the trail north or south of that point, and an optional 'flip' to reverse
the direction the trail reads in (the default is from the high end down)."""
import json,math,gzip,os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import terrain
j=json.load(gzip.open(os.path.join(HERE,'data','osm_trails.json.gz'),'rt',encoding='utf-8'))
DEFS=[('Barking Dogs','Wilder Ranch',['Barking Dogs']),
 ('Jugs','Wilder Ranch',['Jugs']),
 # Mailboxes is split where Chickenboxes (unnamed in OSM, way 96510886) forks off it.
 ('Upper Mailboxes','UCSC to Wilder',['Mailboxes','Red Mailbox','Red Mailbox | Mailboxes'],((36.99683,-122.07584),'N')),
 ('Mailboxes','UCSC to Wilder',['Mailboxes','Red Mailbox','Red Mailbox | Mailboxes'],((36.99683,-122.07584),'S')),
 ('Chickenboxes','UCSC to Wilder',[96510886]),
 # Wally World is split where Chickenboxes meets it.
 ('Upper Wally World','UCSC to Wilder',['Wally World'],((36.99298,-122.07740),'N')),
 ('Lower Wally World','UCSC to Wilder',['Wally World'],((36.99298,-122.07740),'S')),
 ('Wild Boar','Wilder Ranch',['Wild Boar Trail'],'flip'),   # level end to end; ridden from the east end
 ('Enchanted Loop','Wilder Ranch',['Enchanted Loop Trail','Enchanted Loop']),
 ('Engelsman Loop','Wilder Ranch',['Engelsman Loop Trail']),
 ('Sweetness','UCSC upper campus',['Sweetness']),
 ('Magic Carpet','UCSC upper campus',['Upper Magic Carpet','Lower Magic Carpet']),
 ('Yukon','UCSC to Pogonip',['U-Con Trail']),
 ('Emma McCrary','Pogonip',['Emma McCrary Trail']),
 ('Chupacabra','UCSC upper campus',['Chupacabra']),
 ('Cobb','UCSC upper campus',['Cobb']),
 # Dusty's is not named in OSM; this unnamed way was identified by a local rider.
 ("Dusty's",'Pogonip',[1587206484]),
 # Dad Bod is not named in OSM; this unnamed way was identified by a local rider.
 ('Dad Bod','Wilder Ranch',[1023102715]),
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
def fine_terrain(chain,n):
    """One row per sample point, from 3 m elevation along the stretch of trail that point stands for:
    [hillside draining across it in m2 (median), depth of a low spot in the trail in m (0 if none), trail grade in %, hours of direct midwinter sun].
    A low spot only counts on gentle ground: on a steep side slope a mapped line a few metres off reads as a false dip."""
    pr=terrain.profile(chain); Lp=pr[-1]['d'] or 1; m_=len(pr)
    z=[sum(q['z'] for q in pr[max(0,i-1):i+2])/len(pr[max(0,i-1):i+2]) for i in range(m_)]; dips={}
    for i in range(2,m_-2):
        if z[i]>min(z[max(0,i-3):i+4]) or pr[i]['sl']>8: continue
        depth=min(max(z[max(0,i-8):i])-z[i],max(z[i+1:i+9])-z[i])
        if .4<=depth<=1.5: dips[i]=depth      # deeper than that is the trail crossing a gully (which the drainage area already covers), not a puddle-sized sag
    rows=[]
    for k in range(n):
        idx=[i for i in range(m_) if k*Lp/n<=pr[i]['d']<=(k+1)*Lp/n] or [min(m_-1,round((k+.5)/n*(m_-1)))]
        ups=sorted(pr[i]['up'] for i in idx); seg=[pr[i] for i in idx]
        run=(seg[-1]['d']-seg[0]['d']) or 1
        rows.append([round(ups[len(ups)//2]),round(max([dips.get(i,0) for i in idx]),1),round(abs(seg[-1]['z']-seg[0]['z'])/run*100),round(sum(q['sun'] for q in seg)/len(seg),1)])
    return rows
out=[]
for name,area,osm,*opt in DEFS:
    cut=[o for o in opt if isinstance(o,tuple)]; flip='flip' in opt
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
    if cut:   # keep only the part north or south of a fork point
        (flat,flon),side=cut[0]; i=min(range(len(chain)),key=lambda k:m(chain[k],(flat,flon)))
        if m(chain[i],(flat,flon))>15: raise SystemExit(f'{name}: fork point is {m(chain[i],(flat,flon)):.0f} m from the trail')
        A,Bp=chain[:i+1],chain[i:]; north=lambda c:sum(q[0] for q in c)/len(c)
        chain=max(A,Bp,key=north) if side=='N' else min(A,Bp,key=north)
    # Read every trail from its high end down, by the 3 m elevation at its two ends. Loops and level trails (ends within 5 m)
    # keep the order the pieces were joined in. 'flip' in DEFS then reverses the result.
    pr=terrain.profile(chain); z0,z1=pr[0]['z'],pr[-1]['z']
    if (z1-z0>5)!=flip: chain=chain[::-1]; z0,z1=z1,z0
    cum=[0]
    for a,b in zip(chain,chain[1:]): cum.append(cum[-1]+m(a,b))
    L=cum[-1]; n=max(12,min(40,round(L/40))); pts=[]
    for k in range(n):
        t=(k+.5)/n*L; i=max(i for i in range(len(cum)) if cum[i]<=t); i=min(i,len(chain)-2); f=(t-cum[i])/max(cum[i+1]-cum[i],1e-9)
        pts.append([round(chain[i][0]+f*(chain[i+1][0]-chain[i][0]),5),round(chain[i][1]+f*(chain[i+1][1]-chain[i][1]),5)])
    if m(chain[0],chain[-1])<5 and len(chain)>4:   # a closed loop: simplify each half, or the whole thing collapses to its start point
        h=len(chain)//2; simp=dp(chain[:h+1],3)+dp(chain[h:],3)[1:]
    else: simp=dp(chain,3)
    line=[[round(a,5),round(b,5)] for a,b in simp]
    fine=fine_terrain(chain,n)
    print(f"{name:18} {z0:4.0f}->{z1:4.0f} m ways={len(ws):2} length={L/1000:.2f} km samples={n} line pts={len(line)} joins(m)={gaps} closed tags={closed}")
    out.append(dict(name=name,area=area,km=round(L/1000,1),closed=bool(closed),guess=guess,pts=pts,fine=fine,line=line))
js='/* Named trails: geometry from the OpenStreetMap snapshot (c) OpenStreetMap contributors. pts = sample points about every 40 m\n   along the trail (12 to 40 per trail), fine = terrain at each point from 3 m USGS elevation: [hillside draining across the trail in m2,\n   depth of a low spot in m, trail grade in %, hours of direct midwinter sun]. line = the trail itself for drawing. closed = OSM tags some of it bicycle=no or access=no. */\nconst TRAILS = '+json.dumps(out,separators=(',',':')).replace('},{"name"','},\n {"name"')+';\n'
page=os.path.join(HERE,'..','index.html'); h=open(page,encoding='utf-8').read()
a=h.index('/* Named trails:'); b=h.index('];\n',h.index('const TRAILS = ',a))+3
open(page,'w',encoding='utf-8').write(h[:a]+js+h[b:]); print('wrote',len(out),'trails,',len(js),'bytes, into index.html')
