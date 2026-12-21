import json,sys
import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from sda import q
D=os.path.join(HERE,'data','')
box="geometry::STGeomFromText('POLYGON((-122.235 36.945,-122.02 36.945,-122.02 37.135,-122.235 37.135,-122.235 36.945))',4326)"
polys=q(f"SELECT mukey, mupolygonkey, mupolygongeo.STAsText() wkt FROM mupolygon WHERE mupolygongeo.STIntersects({box})=1",timeout=600)
json.dump(polys,open(D+'polys.json','w')); print('polys',len(polys)-1)
keys=sorted({r[0] for r in polys[1:]}); ks=','.join(keys)
mu=q(f"SELECT mu.mukey, mu.musym, mu.muname, l.areasymbol FROM mapunit mu JOIN legend l ON l.lkey=mu.lkey WHERE mu.mukey IN ({ks})")
json.dump(mu,open(D+'mu.json','w')); print('mu',len(mu)-1)
co=q(f"SELECT c.mukey, c.cokey, c.compname, c.comppct_r, c.majcompflag, c.compkind, c.drainagecl, c.hydgrp, c.slope_r, c.taxorder, c.taxsubgrp FROM component c WHERE c.mukey IN ({ks}) ORDER BY c.mukey, c.comppct_r DESC")
json.dump(co,open(D+'co.json','w')); print('co',len(co)-1)
hz=q(f"SELECT c.cokey, h.hzname, h.hzdept_r, h.hzdepb_r, h.sandtotal_r, h.silttotal_r, h.claytotal_r, h.om_r, h.wthirdbar_r, h.wfifteenbar_r, h.wsatiated_r, h.ksat_r, h.dbthirdbar_r, h.fragvol FROM component c JOIN (SELECT ch.*, (SELECT SUM(f.fragvol_r) FROM chfrags f WHERE f.chkey=ch.chkey) fragvol FROM chorizon ch) h ON h.cokey=c.cokey WHERE c.mukey IN ({ks}) AND c.majcompflag='Yes' ORDER BY c.cokey, h.hzdept_r")
json.dump(hz,open(D+'hz.json','w')); print('hz',len(hz)-1)
rs=q(f"SELECT c.cokey, r.reskind, r.resdept_r, r.reshard FROM component c JOIN corestrictions r ON r.cokey=c.cokey WHERE c.mukey IN ({ks}) AND c.majcompflag='Yes'")
json.dump(rs,open(D+'rs.json','w')); print('rs',len(rs)-1)
tx=q(f"SELECT c.cokey, h.hzdept_r, tg.texdesc FROM component c JOIN chorizon h ON h.cokey=c.cokey JOIN chtexturegrp tg ON tg.chkey=h.chkey AND tg.rvindicator='Yes' WHERE c.mukey IN ({ks}) AND c.majcompflag='Yes' AND h.hzdept_r=0")
json.dump(tx,open(D+'tx.json','w')); print('tx',len(tx)-1)
