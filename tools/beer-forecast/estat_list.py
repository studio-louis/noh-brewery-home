import re,html,sys,subprocess,urllib.parse
def month_code(m):
    q={1:'110103',2:'110103',3:'110103',4:'120406',5:'120406',6:'120406',7:'230709',8:'230709',9:'230709',10:'241012',11:'241012',12:'241012'}[m]
    return q+'%02d'%m
def list_tables(y,m,page=1):
    url=("https://www.e-stat.go.jp/stat-search/files?page=%d&layout=datalist&toukei=00200561&tstat=000000330001&cycle=1"
         "&tclass1=000000330001&tclass2=000000330004&tclass3=000000330005&tclass4val=0&year=%d0&month=%s&result_back=1")%(page,y,month_code(m))
    h=subprocess.run(['curl','-s','-m','60','-A','Mozilla/5.0',url],capture_output=True).stdout.decode('utf-8','ignore')
    return h
def parse(h):
    # each data row: article with table number, title, links file-download?statInfId=..&fileKind=..
    rows=[]
    for blk in re.split(r'<article',h)[1:]:
        t=re.sub(r'<script.*?</script>','',blk,flags=re.S)
        txt=re.sub(r'<[^>]+>',' ',t); txt=re.sub(r'\s+',' ',html.unescape(txt)).strip()
        ids=re.findall(r'file-download\?statInfId=(\d+)&(?:amp;)?fileKind=(\d+)',blk)
        db=re.findall(r'dbview\?sid=(\d+)',blk)
        rows.append((txt[:230],ids,db))
    return rows
if __name__=='__main__':
    y=int(sys.argv[1]); m=int(sys.argv[2]); kw=sys.argv[3] if len(sys.argv)>3 else ''
    h=list_tables(y,m)
    tot=re.search(r'([\d,]+)\s*件',re.sub(r'<[^>]+>',' ',h))
    rows=parse(h)
    print('rows',len(rows))
    for r in rows:
        if kw in r[0]: print(r)
