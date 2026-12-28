import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import json,datetime,sys
import numpy as np,pandas as pd
import statsmodels.api as sm
df=pd.read_csv(ROOT+'/data/daily.csv',parse_dates=['date'])   # build_daily.py が作る、全国の日ごとの表
def third_sunday_june(y):
    d=datetime.date(y,6,1); s=[d+datetime.timedelta(i) for i in range(30) if (d+datetime.timedelta(i)).weekday()==6]; return s[2]
def design(df,spec='spline',special='ind'):
    X=pd.DataFrame(index=df.index)
    for k in range(1,7): X[f'dow{k}']=(df.dow==k).astype(float)
    hol_wd=((df.hol==1)&(df.dow<5)).astype(float)
    X['hol_wd']=hol_wd
    nxt=df.hol.shift(-1).fillna(0)
    X['prehol']=((nxt==1)&(df.dow<4)&(df.hol==0)).astype(float)
    md=df.m*100+df.d
    sp=[]
    for mmdd in list(range(1220,1232))+list(range(101,108))+list(range(808,818))+list(range(427,431))+list(range(501,508)):
        nm=f's{mmdd:04d}'; X[nm]=(md==mmdd).astype(float); sp.append(nm)
    fd=pd.Series(0.0,index=df.index); fs=pd.Series(0.0,index=df.index)
    for y in df.y.unique():
        t=third_sunday_june(int(y)); fd[df.date==pd.Timestamp(t)]=1.0; fs[df.date==pd.Timestamp(t-datetime.timedelta(1))]=1.0
    X['fathers_sun']=fd; X['fathers_sat']=fs
    T=df.tx
    if spec=='lin': X['T']=T
    elif spec=='spline':
        X['T']=T
        for k in (12,20,28): X[f'T{k}']=np.clip(T-k,0,None)
    X['rf']=df.rf; X['rf10']=df.rf10
    return X,sp
def shock_mask(df):
    w=[('2019-09-10','2019-10-20'),('2020-09-20','2020-10-10'),('2022-09-20','2022-10-10'),('2023-09-20','2023-10-10'),('2025-03-20','2025-04-10'),('2026-09-20','2026-10-10')]
    m=pd.Series(False,index=df.index)
    for a,b in w: m|=(df.date>=a)&(df.date<=b)
    return m
def fit(df,ycol,spec='spline',start=None,drop_shock=True):
    d=df.copy()
    if start: d=d[d.date>=start]
    if drop_shock: d=d[~shock_mask(d)]
    d=d[d[ycol]>0]
    X,sp=design(d,spec)
    fe=pd.get_dummies(d.ym,prefix='ym',dtype=float)
    XX=pd.concat([X,fe],axis=1)
    y=np.log(d[ycol])
    res=sm.OLS(y,XX).fit(cov_type='HAC',cov_kwds={'maxlags':7})
    return res,X.columns.tolist(),d
if __name__=='__main__':
    ycol=sys.argv[1]; spec=sys.argv[2]; start=sys.argv[3] if len(sys.argv)>3 else None
    res,cols,d=fit(df,ycol,spec,start)
    print(ycol,spec,'n',int(res.nobs),'R2',round(res.rsquared,4),'resid sd',round(float(np.sqrt(res.scale)),4))
    for c in cols:
        if c.startswith('s') and c[1:].isdigit(): continue
        print(f'  {c:12s} {res.params[c]:+.4f}  se {res.bse[c]:.4f}  t {res.tvalues[c]:+.1f}')
    print('  special:',' '.join(f"{c[1:]}:{res.params[c]:+.2f}" for c in cols if c.startswith('s') and c[1:].isdigit()))
