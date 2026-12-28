import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import json,datetime,calendar,math
import numpy as np,pandas as pd,jpholiday
W={'札幌':25080,'仙台':39628,'東京':230638,'新潟':24078,'名古屋':72563,'大阪':102132,'広島':34919,'高松':17912,'福岡':61742,'那覇':6771}
tw=sum(W.values()); W={k:v/tw for k,v in W.items()}
def build():
    K=json.load(open(ROOT+'/data/kakei616.json',encoding='utf-8'))
    O=json.load(open(ROOT+'/data/obs_daily.json',encoding='utf-8'))   # dl_jma.py と parse_obs.py で作る（大きいのでリポジトリには入れていない）
    N=json.load(open(ROOT+'/data/normals_daily.json',encoding='utf-8'))
    recs=[]
    for ym,v in sorted(K.items()):
        y=int(ym[:4]); m=int(ym[4:]); nd=calendar.monthrange(y,m)[1]
        it=v['items']
        hap=it.get('発泡酒') or it.get('発泡酒・ビール風アルコール飲料')
        for d in range(1,nd+1):
            dt=datetime.date(y,m,d); key=f'{ym}{d:02d}'
            r={'date':dt,'beer':it['ビール'][d-1],'insyu':it['飲酒代'][d-1],'sake':it['酒類'][d-1],'food':it['食料'][d-1],'cons':it['消費支出'][d-1],'hap':hap[d-1] if hap else None,'chu':it['チューハイ・カクテル'][d-1]}
            tx=tm=pr=rf=rf10=sun=0.0
            for c,w in W.items():
                o=O[c][key]
                tx+=w*o[0]; tm+=w*o[2]; pr+=w*(o[3] or 0.0); rf+=w*(1.0 if (o[3] or 0)>=1.0 else 0.0); rf10+=w*(1.0 if (o[3] or 0)>=10.0 else 0.0); sun+=w*(o[5] or 0.0)
            r.update(tx=tx,tm=tm,pr=pr,rf=rf,rf10=rf10,sun=sun)
            # national weighted normal tmax
            nx=0.0
            for c,w in W.items():
                nn=[x for x in N[c] if x[0]==m and x[1]==d][0]
                nx+=w*nn[2]
            r['nx']=nx
            recs.append(r)
    df=pd.DataFrame(recs)
    df['date']=pd.to_datetime(df['date'])
    df['y']=df.date.dt.year; df['m']=df.date.dt.month; df['d']=df.date.dt.day; df['dow']=df.date.dt.dayofweek; df['doy']=df.date.dt.dayofyear
    df['ym']=df.y*100+df.m
    df['hol']=[1 if jpholiday.is_holiday(x.date()) else 0 for x in df.date]
    return df
if __name__=='__main__':
    df=build(); df.to_csv(ROOT+'/data/daily.csv',index=False)
    print(df.shape, df.date.min(), df.date.max())
    print(df[['beer','insyu','sake','tx','nx','rf']].describe().round(2).to_string())
    print(df.groupby('y')[['beer','insyu']].mean().round(1).to_string())
    print(df.groupby('m')[['beer','insyu','tx','nx']].mean().round(1).to_string())
    print(df.groupby('dow')[['beer','insyu']].mean().round(1).to_string())
