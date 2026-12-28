import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,datetime,numpy as np,pandas as pd,statsmodels.api as sm,jpholiday
sys.path.insert(0,ROOT)
import step1 as S
df=S.df
SPECIAL=list(range(1220,1232))+list(range(101,108))+list(range(808,818))+list(range(427,431))+list(range(501,508))
GROUPS={'ye':(1227,1231),'ny':(101,103),'obon':(811,815),'gw':(429,505),'xmas':(1223,1225)}
KNOT=26.0
def design(d,weather=True):
    X=pd.DataFrame(index=d.index)
    for k in range(1,7): X[f'dow{k}']=(d.dow==k).astype(float)
    X['hol_wd']=((d.hol==1)&(d.dow<5)).astype(float)
    nxt=d.hol.shift(-1).fillna(0)
    X['prehol']=((nxt==1)&(d.dow<4)&(d.hol==0)).astype(float)
    md=d.m*100+d.d
    for mmdd in SPECIAL: X[f's{mmdd:04d}']=(md==mmdd).astype(float)
    fd=pd.Series(0.0,index=d.index); fs=pd.Series(0.0,index=d.index)
    for y in d.y.unique():
        t=S.third_sunday_june(int(y)); fd[d.date==pd.Timestamp(t)]=1.0; fs[d.date==pd.Timestamp(t-datetime.timedelta(1))]=1.0
    X['fathers_sun']=fd; X['fathers_sat']=fs
    we=(d.dow>=5); fri=(d.dow==4)
    for g,(a,b) in GROUPS.items():
        X[f'{g}_we']=(md.between(a,b)&we).astype(float); X[f'{g}_fri']=(md.between(a,b)&fri).astype(float)
    if weather:
        X['T']=d.tx; X['T26']=np.clip(d.tx-KNOT,0,None); X['rf']=d.rf
    return X
def fit1(ycol,start=None,weather=True):
    d=df.copy()
    if start: d=d[d.date>=start]
    d=d[~S.shock_mask(d)]; d=d[d[ycol]>0]
    X=design(d,weather)
    X=X.loc[:,X.sum()!=0]
    fe=pd.get_dummies(d.ym,prefix='ym',dtype=float)
    res=sm.OLS(np.log(d[ycol]),pd.concat([X,fe],axis=1)).fit(cov_type='HAC',cov_kwds={'maxlags':7})
    return res,X.columns.tolist(),d
if __name__=='__main__':
    for ycol,start,w in (('beer',None,True),('insyu','2023-01-01',False),('insyu','2023-01-01',True)):
        res,cols,d=fit1(ycol,start,w)
        print('==',ycol,start,'weather',w,'n',int(res.nobs),'R2',round(res.rsquared,4),'sd',round(float(np.sqrt(res.scale)),4))
        print(' '.join(f"{c}:{res.params[c]:+.3f}" for c in cols if not (c.startswith('s') and c[1:].isdigit())))
        print(' t:',' '.join(f"{c}:{res.tvalues[c]:+.1f}" for c in cols if c.endswith('_we') or c.endswith('_fri') or c in ('T','T26','rf','prehol','hol_wd')))
        r=res.resid; dd=d.assign(r=r)
        print(' resid by day-of-month (x100):',' '.join(f"{int(k)}:{v*100:+.0f}" for k,v in dd.groupby('d').r.mean().items()))
