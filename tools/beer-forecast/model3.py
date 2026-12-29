import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,datetime,numpy as np,pandas as pd,statsmodels.api as sm,jpholiday
sys.path.insert(0,ROOT)
import step1 as S, model as M
df=S.df
MLEN=[31,28,31,30,31,30,31,31,30,31,30,31]
MSTART=np.cumsum([0]+MLEN[:-1])
def pos(m,d):
    """position in a 365-day year (0-based, day centre); Feb 29 -> 59.0"""
    m=np.asarray(m); d=np.asarray(d)
    p=MSTART[m-1]+d-0.5
    return np.where((m==2)&(d==29),59.0,p)
KNOTS=[]
for m in range(1,13):
    L=MLEN[m-1]; s=MSTART[m-1]
    KNOTS+=[s+5.0,s+15.0,s+20+(L-20)/2.0]
KNOTS=np.array(KNOTS)  # 36 knot positions (days from Jan 1, 0..365)
def hat(p):
    """periodic linear-interpolation weights onto 36 knots; returns (n,36)"""
    p=np.asarray(p,float); n=len(p); H=np.zeros((n,36))
    kn=np.concatenate([[KNOTS[-1]-365],KNOTS,[KNOTS[0]+365]])
    idx=np.searchsorted(kn,p,side='right')-1
    for i in range(n):
        j=idx[i]; a,b=kn[j],kn[j+1]; w=(p[i]-a)/(b-a)
        H[i,(j-1)%36]+=1-w; H[i,j%36]+=w
    return H
SPECIAL2=list(range(1224,1232))+[101,102,103]+list(range(811,816))+[429,430]+list(range(501,506))
GROUPS=M.GROUPS
ZERO={'beer':[],'insyu':[]}
def base_design(d,nobase=()):
    X=pd.DataFrame(index=d.index)
    for k in range(1,7): X[f'dow{k}']=(d.dow==k).astype(float)
    X['hol_wd']=((d.hol==1)&(d.dow<5)).astype(float)
    nxt=d.hol.shift(-1).fillna(0)
    X['prehol']=((nxt==1)&(d.dow<4)&(d.hol==0)).astype(float)
    fd=pd.Series(0.0,index=d.index); fs=pd.Series(0.0,index=d.index)
    for y in d.y.unique():
        t=S.third_sunday_june(int(y)); fd[d.date==pd.Timestamp(t)]=1.0; fs[d.date==pd.Timestamp(t-datetime.timedelta(1))]=1.0
    X['fathers_sun']=fd; X['fathers_sat']=fs
    # 3連休（月曜が祝日）の金・土・日。行事の期間（GROUPS）は日付ごとの効果で表しているので、のぞく
    md=d.m*100+d.d; inw=pd.Series(False,index=d.index)
    for a,b in GROUPS.values(): inw|=md.between(a,b)
    mon=lambda k: pd.Series([jpholiday.is_holiday((t+pd.Timedelta(days=k)).date()) for t in d.date],index=d.index)
    sun=(d.dow==6)&mon(1)&~inw; sat=(d.dow==5)&mon(2)&~inw; fr=(d.dow==4)&(d.hol==0)&mon(3)&~inw
    X['ren_all']=(fr|sat|sun).astype(float)      # 家で飲む：金・土・日をまとめた1つの効果（別々にするより、2025〜26年によく当たった）
    X['ren_sun']=sun.astype(float)               # お店で飲む：日曜だけ（金・土は、はっきりした差が出なかった）
    for k in range(2,32): X[f'dom{k}']=(d.d==k).astype(float)
    return X[[c for c in X.columns if not any(c.startswith(q) for q in nobase)]]
def spec_design(d):
    X=pd.DataFrame(index=d.index); md=d.m*100+d.d
    for mmdd in SPECIAL2: X[f's{mmdd:04d}']=(md==mmdd).astype(float)
    we=(d.dow>=5); fri=(d.dow==4)
    for g,(a,b) in GROUPS.items():
        X[f'{g}_we']=(md.between(a,b)&we).astype(float); X[f'{g}_fri']=(md.between(a,b)&fri).astype(float)
    return X.loc[:,X.sum()>0]
def fit(ycol,start,weather,train_end=None,drop=(),nobase=()):
    d=df.copy()
    if start: d=d[d.date>=start]
    if train_end: d=d[d.date<=train_end]
    d=d[~S.shock_mask(d)]; d=d[d[ycol]>0]
    y=np.log(d[ycol])
    # ---- step 1: within-month (ym FE)
    Xb=base_design(d,nobase); Xs=spec_design(d).drop(columns=[c for c in drop if c in spec_design(d).columns])
    Xw=pd.DataFrame({'T':d.tx,'T26':np.clip(d.tx-M.KNOT,0,None),'rf':d.rf},index=d.index) if weather else pd.DataFrame(index=d.index)
    fe=pd.get_dummies(d.ym,prefix='ym',dtype=float)
    r1=sm.OLS(y,pd.concat([Xb,Xs,Xw,fe],axis=1)).fit(cov_type='HAC',cov_kwds={'maxlags':7})
    p1=r1.params; t1=r1.tvalues
    bT=float(p1.get('T',0)); bT26=float(p1.get('T26',0)); rho=float(p1.get('rf',0))
    f=lambda T: bT*np.asarray(T)+bT26*np.clip(np.asarray(T)-M.KNOT,0,None)
    rclim=df.groupby('m').rf.mean()
    wfx=(f(d.tx.values)-f(d.nx.values))+rho*(d.rf.values-rclim.reindex(d.m).values) if weather else 0.0
    fixed=Xb.values@p1[Xb.columns].values + wfx
    # ---- step 2: joint baseline (36 hats) + specials + year FE, with step-1 DOW/dom/weather held fixed
    z=y.values-fixed
    H=pd.DataFrame(hat(pos(d.m.values,d.d.values)),index=d.index,columns=[f'h{j}' for j in range(36)])
    yfe=pd.get_dummies(d.y,prefix='y',dtype=float).iloc[:,1:]
    r2=sm.OLS(z,pd.concat([H,Xs,yfe],axis=1)).fit(cov_type='HAC',cov_kwds={'maxlags':7})
    p2=r2.params; t2=r2.tvalues
    hv=p2[H.columns].values
    out=dict(ycol=ycol,weather=weather,p1=p1.to_dict(),t1=t1.to_dict(),p2=p2.to_dict(),t2=t2.to_dict(),hv=hv,bT=bT,bT26=bT26,rho=rho,f=f,rclim=rclim.to_dict(),bcols=list(Xb.columns),scols=list(Xs.columns),r2_1=r1.rsquared,n=int(r1.nobs),sd=float(np.sqrt(r1.scale)),resid2_sd=float(np.sqrt(r2.scale)),nobase=tuple(nobase),r1=r1,aic=float(r1.aic),bic=float(r1.bic))
    return out
def predict_log(mo,dd,use_weather=True):
    Xb=base_design(dd,mo.get('nobase',())); Xs=spec_design(dd)
    e=Xb.values@np.array([mo['p1'][c] for c in Xb.columns])
    for c in Xs.columns:
        if c in mo['scols']: e=e+mo['p2'][c]*Xs[c].values
    e=e+hat(pos(dd.m.values,dd.d.values))@mo['hv']
    if mo['weather'] and use_weather:
        rc=pd.Series(mo['rclim']).reindex(dd.m).values
        e=e+(mo['f'](dd.tx.values)-mo['f'](dd.nx.values))+mo['rho']*(dd.rf.values-rc)
    return e
def holdout(ycol,start,weather,drop=(),nobase=()):
    mo=fit(ycol,start,weather,train_end='2024-12-31',drop=drop,nobase=nobase)
    te=df[(df.date>='2025-01-01')]; te=te[~S.shock_mask(te)]; te=te[te[ycol]>0]
    out={}
    for uw in ((True,False) if weather else (False,)):
        pl=predict_log(mo,te,uw); al=np.log(te[ycol].values); a=[];q=[]
        for yy in (2025,2026):
            mk=(te.y==yy).values; a.append(al[mk]-al[mk].mean()); q.append(pl[mk]-pl[mk].mean())
        a=np.concatenate(a); q=np.concatenate(q); err=np.exp(q-a)-1
        out[uw]=dict(n=len(a),corr=float(np.corrcoef(a,q)[0,1]),r2=float(1-np.sum((a-q)**2)/np.sum(a**2)),med=float(np.median(np.abs(err))),p80=float(np.percentile(np.abs(err),80)))
    return out
if __name__=='__main__':
    for ycol,start,weather,nb in (('beer','2019-01-01',True,('ren_sun',)),('insyu','2023-01-01',False,('fathers','ren_all'))):
        mo=fit(ycol,start,weather,nobase=nb)
        print('==',ycol,'n',mo['n'],'R2_1',round(mo['r2_1'],4),'bT',round(mo['bT'],5),'bT26',round(mo['bT26'],5),'rho',round(mo['rho'],4))
        print(' base dow/hol:',' '.join(f"{c}:{mo['p1'][c]:+.3f}" for c in mo['bcols'] if not c.startswith('dom')))
        print(' specials:',' '.join(f"{c}:{mo['p2'][c]:+.2f}(t{mo['t2'][c]:+.1f})" for c in mo['scols']))
        hv=mo['hv']-np.mean(mo['hv']); print(' 旬 baseline x100:',' '.join(f"{v*100:+.0f}" for v in hv))
        print(' holdout:',{k:{a:round(b,3) for a,b in v.items()} for k,v in holdout(ycol,start,weather,nobase=nb).items()})
