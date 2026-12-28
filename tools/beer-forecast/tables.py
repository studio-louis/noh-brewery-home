import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,datetime,math,numpy as np,collections
sys.path.insert(0,ROOT)
import engine,prefs
P=json.load(open(ROOT+'/out/params_full.json',encoding='utf-8'))
E=engine.Engine(P)
def days(a,b):
    d=a
    while d<=b:
        yield d; d+=datetime.timedelta(1)
def nat(kind,dt): return E.index(kind,dt,E.tnat(dt),P['rnat'][dt.month-1])
if __name__=='__main__':
    for kind in ('beer','out'):
        v=[(d,nat(kind,d)) for d in days(datetime.date(2027,1,1),datetime.date(2027,12,31))]
        a=np.array([x[1] for x in v])
        print('==',kind,'2027 national-normal: mean',round(a.mean(),1),'min',round(a.min(),1),'max',round(a.max(),1),'pcts 5/25/50/75/90/95/99:',[round(float(np.percentile(a,q)),0) for q in (5,25,50,75,90,95,99)])
        bym=collections.defaultdict(list); byw=collections.defaultdict(list)
        for d,x in v: bym[d.month].append(x); byw[d.weekday()].append(x)
        print(' month mean:',' '.join(f"{m}:{np.mean(bym[m]):.0f}" for m in range(1,13)))
        print(' dow mean  :',' '.join(f"{'月火水木金土日'[w]}:{np.mean(byw[w]):.0f}" for w in range(7)))
        top=sorted(v,key=lambda t:-t[1])[:12]; print(' top:',' '.join(f"{d.month}/{d.day}({'月火水木金土日'[d.weekday()]}){x:.0f}" for d,x in top))
        low=sorted(v,key=lambda t:t[1])[:6]; print(' low:',' '.join(f"{d.month}/{d.day}({'月火水木金土日'[d.weekday()]}){x:.0f}" for d,x in low))
    # prefecture climatology (beer): annual mean & monthly mean over 2025-2028 calendars
    res={}
    for jis,slug,name,code in prefs.PREFS:
        mm=collections.defaultdict(list)
        for d in days(datetime.date(2025,1,1),datetime.date(2028,12,31)): mm[d.month].append(E.clim('beer',d,slug))
        res[slug]=[float(np.mean(mm[m])) for m in range(1,13)]
    ann={s:np.mean(v) for s,v in res.items()}
    srt=sorted(ann.items(),key=lambda t:-t[1])
    print('pref annual mean top:',[(s,round(v,1)) for s,v in srt[:6]],'bottom:',[(s,round(v,1)) for s,v in srt[-6:]])
    for s in ('hokkaido','tokyo','hiroshima','okinawa','ishikawa'):
        print(' ',s,' '.join(f"{x:.0f}" for x in res[s]))
