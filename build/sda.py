import json,sys,requests
def q(sql,timeout=180):
    r=requests.post('https://sdmdataaccess.sc.egov.usda.gov/Tabular/post.rest',json={'format':'JSON+COLUMNNAME','query':sql},timeout=timeout)
    if r.status_code!=200: raise RuntimeError(f'{r.status_code} {r.text[:400]}')
    j=r.json()
    return j.get('Table',[])
if __name__=='__main__':
    t=q(sys.argv[1]); 
    for row in t[:60]: print(row)
    print(len(t)-1,'rows')
