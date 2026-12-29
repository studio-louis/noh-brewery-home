import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,math,datetime,numpy as np,pandas as pd,jpholiday
sys.path.insert(0,ROOT)
import model3 as M3, model as M, build_daily as BD, prefs, engine
N=json.load(open(ROOT+'/data/normals_daily.json',encoding='utf-8'))
NM=json.load(open(ROOT+'/data/normals_monthly.json',encoding='utf-8'))
W=BD.W
CAP={'北海道':'札幌','青森県':'青森','岩手県':'盛岡','宮城県':'仙台','秋田県':'秋田','山形県':'山形','福島県':'福島','茨城県':'水戸','栃木県':'宇都宮','群馬県':'前橋','埼玉県':'さいたま','千葉県':'千葉','東京都':'東京','神奈川県':'横浜','新潟県':'新潟','富山県':'富山','石川県':'金沢','福井県':'福井','山梨県':'甲府','長野県':'長野','岐阜県':'岐阜','静岡県':'静岡','愛知県':'名古屋','三重県':'津','滋賀県':'大津','京都府':'京都','大阪府':'大阪','兵庫県':'神戸','奈良県':'奈良','和歌山県':'和歌山','鳥取県':'鳥取','島根県':'松江','岡山県':'岡山','広島県':'広島','山口県':'山口','徳島県':'徳島','香川県':'高松','愛媛県':'松山','高知県':'高知','福岡県':'福岡','佐賀県':'佐賀','長崎県':'長崎','熊本県':'熊本','大分県':'大分','宮崎県':'宮崎','鹿児島県':'鹿児島','沖縄県':'那覇'}
DAYS=[31,29,31,30,31,30,31,31,30,31,30,31]
BEER_NOBASE=('ren_sun',)            # 家：3連休は金・土・日をまとめた1つの効果（ren_all）
OUT_NOBASE=('fathers','ren_all')   # お店：3連休は日曜だけの効果（ren_sun）。父の日は入れない
def grid(st,idx):
    g=[[None]*DAYS[m] for m in range(12)]
    for (m,d,tx,tn,tm,pr,sun) in N[st]: g[m-1][d-1]=(tx,tn,tm,pr,sun)[idx]
    return g
def kind_params(mo):
    p1=mo['p1']; p2=mo['p2']
    dom=np.array([0.0]+[p1.get(f'dom{k}',0.0) for k in range(2,32)])
    cnt=np.array([12*8]*28+[11*8,11*8,7*8],float); dom=dom-np.average(dom,weights=cnt)
    hv=np.array(mo['hv'])
    return dict(dow=[0.0]+[round(float(p1[f'dow{k}']),5) for k in range(1,7)],hol_wd=round(float(p1['hol_wd']),5),prehol=round(float(p1['prehol']),5),
        ren=[round(float(p1.get('ren_all',0.0)),5)]*2+[round(float(p1.get('ren_all',0.0)+p1.get('ren_sun',0.0)),5)],   # 3連休の 金・土・日
        fathers_sun=round(float(p1.get('fathers_sun',0.0)),5),fathers_sat=round(float(p1.get('fathers_sat',0.0)),5),
        special={str(int(c[1:])):round(float(p2[c]),5) for c in mo['scols'] if c[0]=='s' and c[1:].isdigit()},
        group={g:[round(float(p2.get(f'{g}_we',0.0)),5),round(float(p2.get(f'{g}_fri',0.0)),5)] for g in M.GROUPS},
        dom=[round(float(x),5) for x in dom],base=[round(float(x),5) for x in hv],
        bT=round(mo['bT'],6),bT26=round(mo['bT26'],6),rho=round(mo['rho'],5))
def main():
    # お店（外食の飲酒代）は、父の日の効果が統計的にはっきりしない（2変数の同時検定 p=0.13）ので、式に入れない
    beer=M3.fit('beer','2019-01-01',True,nobase=BEER_NOBASE); ins=M3.fit('insyu','2023-01-01',False,nobase=OUT_NOBASE)
    P=dict(version='2026.12.2',knotT=M.KNOT,knots=[float(x) for x in M3.KNOTS],groups={g:list(v) for g,v in M.GROUPS.items()})
    P['beer']=kind_params(beer); P['out']=kind_params(ins)
    # national references
    tn=[[0.0]*DAYS[m] for m in range(12)]
    for c,w in W.items():
        g=grid(c,0)
        for m in range(12):
            for d in range(DAYS[m]): tn[m][d]+=w*g[m][d]
    P['tnat']=[[round(x,2) for x in r] for r in tn]
    ml=[31,28.25,31,30,31,30,31,31,30,31,30,31]
    P['rnat']=[round(sum(w*NM[c]['rain1'][m]/ml[m] for c,w in W.items()),4) for m in range(12)]
    hol=[]
    d=datetime.date(2019,1,1)
    while d<=datetime.date(2029,12,31):
        if jpholiday.is_holiday(d): hol.append(d.isoformat())
        d+=datetime.timedelta(1)
    P['holidays']=hol
    P['pref']={}
    for jis,slug,name,code in prefs.PREFS:
        st=CAP[name]
        P['pref'][slug]=dict(tx=grid(st,0),tn=grid(st,1),rain=[round(NM[st]['rain1'][m]/ml[m],4) for m in range(12)])
    # normalisation: mean over 2025-01-01..2028-12-31 of exp(base+cal) = 1
    E=engine.Engine(P)
    for kind in ('beer','out'):
        P[kind]['norm']=0.0
        vals=[]; d=datetime.date(2025,1,1)
        while d<=datetime.date(2028,12,31):
            vals.append(math.exp(E.base(kind,d)+E.cal(kind,d))); d+=datetime.timedelta(1)
        P[kind]['norm']=round(math.log(sum(vals)/len(vals)),6)
    json.dump(P,open(ROOT+'/out/params_full.json','w'),ensure_ascii=False)
    meta=dict(beer=dict(n=beer['n'],r2=beer['r2_1'],sd=beer['sd'],t={k:float(v) for k,v in beer['t1'].items() if k in ('T','T26','rf','hol_wd','prehol','ren_all','dow4','dow5','dow6')},rclim=beer['rclim']),
              out=dict(n=ins['n'],r2=ins['r2_1'],sd=ins['sd'],t={k:float(v) for k,v in ins['t1'].items() if k in ('hol_wd','prehol','ren_sun','dow4','dow5','dow6')}),
              holdout=dict(beer=M3.holdout('beer','2019-01-01',True,nobase=BEER_NOBASE),out=M3.holdout('insyu','2023-01-01',False,nobase=OUT_NOBASE)))
    json.dump(meta,open(ROOT+'/out/model_meta.json','w'),ensure_ascii=False,default=float)
    # consistency check against regression predictions (national, actual weather)
    df=M3.df; te=df[(df.date>='2025-06-01')&(df.date<='2025-06-30')]
    pl=M3.predict_log(beer,te,True)
    ok=[]
    for (i,r),v in zip(te.iterrows(),pl):
        dt=r.date.date()
        mine=E.base('beer',dt)+E.cal('beer',dt)+(E.f('beer',r.tx)-E.f('beer',r.nx))+P['beer']['rho']*(r.rf-beer['rclim'][dt.month])
        ok.append(abs(mine-(v-0)))
    # predict_log includes year-FE baseline offset? (no: hats only) -> compare differences
    print('max abs diff engine vs regression (June 2025):',round(max(ok),6),' (tnat vs nx max diff:',round(max(abs(E.tnat(r.date.date())-r.nx) for _,r in te.iterrows()),4),')')
    print('rnat',P['rnat']); print('sample rclim',{k:round(v,3) for k,v in beer['rclim'].items()})
    print('norm',P['beer']['norm'],P['out']['norm'])
    print('beer',{k:P['beer'][k] for k in ('dow','hol_wd','prehol','ren','fathers_sun','bT','bT26','rho')})
    print('out',{k:P['out'][k] for k in ('dow','hol_wd','prehol','ren','bT','rho')})
    print('meta',json.dumps(meta['holdout'],default=float)[:400])
if __name__=='__main__': main()      # 読みこんだだけで out/ を書きかえないように
