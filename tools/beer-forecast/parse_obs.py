import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,re,glob,os
sys.path.insert(0,ROOT)
import htmltab
ST=json.load(open(ROOT+'/data/stations_etrn.json',encoding='utf-8'))
def num(s):
    s=re.sub(r'[\)\]\*\s]','',s)
    if s in ('','--','×','///','#'): return None
    try: return float(s)
    except: return None
def obsm():
    out={}
    for p in sorted(glob.glob(ROOT+'/data/obsm/*.html')):
        n,y=os.path.basename(p)[:-5].split('_'); y=int(y)
        h=open(p,encoding='utf-8',errors='ignore').read()
        big=max(htmltab.tables(h),key=len)
        typ=ST[n][1]
        for r in big:
            c=[x[0] for x in r]
            if not re.fullmatch(r'\d+',c[0] or ''): continue
            m=int(c[0])
            if typ=='s': pr,tm,tx,tn,sun=num(c[3]),num(c[7]),num(c[8]),num(c[9]),num(c[19])
            else: pr,tm,tx,tn,sun=num(c[1]),num(c[5]),num(c[6]),num(c[7]),num(c[17])
            out.setdefault(n,{})[f'{y}{m:02d}']=(tm,tx,tn,pr,sun)
    json.dump(out,open(ROOT+'/data/obs_monthly.json','w'),ensure_ascii=False)
    print('obsm stations',len(out),'広島 202507',out['広島'].get('202507'),'さいたま 202507',out['さいたま'].get('202507'),'那覇 202601',out['那覇'].get('202601'))
    miss=[(n,k) for n in out for k,v in out[n].items() if v[1] is None and k<='202610']
    print('missing Tmax',miss[:10])
def obsd():
    out={}
    for p in sorted(glob.glob(ROOT+'/data/obsd/*.html')):
        n,ym=os.path.basename(p)[:-5].split('_')
        h=open(p,encoding='utf-8',errors='ignore').read()
        big=max(htmltab.tables(h),key=len)
        for r in big:
            c=[x[0] for x in r]
            if not re.fullmatch(r'\d+',c[0] or '') or len(c)<20: continue
            d=int(c[0])
            out.setdefault(n,{})[f'{ym}{d:02d}']=(num(c[7]),num(c[8]),num(c[6]),num(c[3]),num(c[9]),num(c[16]),c[19])
    json.dump(out,open(ROOT+'/data/obs_daily.json','w'),ensure_ascii=False)
    print('obsd stations',{k:len(v) for k,v in out.items()})
    print('東京 20250701',out.get('東京',{}).get('20250701'))
if __name__=='__main__':
    if sys.argv[1]=='m': obsm()
    else: obsd()
