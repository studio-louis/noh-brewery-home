import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import json,numpy as np,pandas as pd,statsmodels.api as sm,sys
K=json.load(open(ROOT+'/data/kakei41.json',encoding='utf-8'))
OM=json.load(open(ROOT+'/data/obs_monthly.json',encoding='utf-8'))
CITY={'札幌市':'札幌','青森市':'青森','盛岡市':'盛岡','仙台市':'仙台','秋田市':'秋田','山形市':'山形','福島市':'福島','水戸市':'水戸','宇都宮市':'宇都宮','前橋市':'前橋','さいたま市':'さいたま','千葉市':'千葉','東京都区部':'東京','横浜市':'横浜','新潟市':'新潟','富山市':'富山','金沢市':'金沢','福井市':'福井','甲府市':'甲府','長野市':'長野','岐阜市':'岐阜','静岡市':'静岡','名古屋市':'名古屋','津市':'津','大津市':'大津','京都市':'京都','大阪市':'大阪','神戸市':'神戸','奈良市':'奈良','和歌山市':'和歌山','鳥取市':'鳥取','松江市':'松江','岡山市':'岡山','広島市':'広島','山口市':'山口','徳島市':'徳島','高松市':'高松','松山市':'松山','高知市':'高知','福岡市':'福岡','佐賀市':'佐賀','長崎市':'長崎','熊本市':'熊本','大分市':'大分','宮崎市':'宮崎','鹿児島市':'鹿児島','那覇市':'那覇'}
def build():
    rec=[]
    for ym,v in sorted(K.items()):
        for city,st in CITY.items():
            d=v['d'].get(city)
            if not d: continue
            o=OM[st].get(ym)
            rec.append(dict(ym=int(ym),city=city,beer=(d.get('ビール') or {}).get('支出金額'),beerf=(d.get('ビール') or {}).get('購入頻度'),insyu=(d.get('飲酒代') or {}).get('支出金額'),n=(v['n'].get(city) or {}).get('n'),tx=o[1],tm=o[0],pr=o[3]))
    return pd.DataFrame(rec)
def ppml(d,ycol,terms,label):
    d=d.dropna(subset=[ycol,'tx','n']).copy()
    X=pd.DataFrame({k:f(d) for k,f in terms.items()},index=d.index)
    fe=pd.concat([pd.get_dummies(d.city,prefix='c',dtype=float),pd.get_dummies(d.ym,prefix='t',dtype=float).iloc[:,1:]],axis=1)
    XX=pd.concat([X,fe],axis=1)
    res=sm.GLM(d[ycol],XX,family=sm.families.Poisson(),freq_weights=d.n/d.n.mean()).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(d.city)[0]})
    print(label,ycol,'n',len(d),' '.join(f"{k}:{res.params[k]:+.4f}(se{res.bse[k]:.4f},z{res.tvalues[k]:+.1f})" for k in X.columns))
    return res
if __name__=='__main__':
    p=build(); p.to_pickle(ROOT+'/data/panel.pkl')
    print(p.shape, p.city.nunique(), p.ym.min(), p.ym.max(), 'zeros beer',int((p.beer==0).sum()),'na',int(p.beer.isna().sum()),'n mean',round(p.n.mean(),1))
    p['m']=p.ym%100
    ppml(p,'beer',{'tx':lambda d:d.tx},'[all]')
    ppml(p,'beer',{'tx':lambda d:d.tx,'tx26':lambda d:np.clip(d.tx-26,0,None)},'[all]')
    ppml(p,'beer',{'tx_sum':lambda d:d.tx*d.m.isin([6,7,8,9]),'tx_win':lambda d:d.tx*d.m.isin([12,1,2,3]),'tx_sho':lambda d:d.tx*d.m.isin([4,5,10,11])},'[all]')
    ppml(p[p.ym>=202201],'beer',{'tx':lambda d:d.tx},'[2022+]')
    ppml(p,'beerf',{'tx':lambda d:d.tx},'[freq]')
    ppml(p[p.ym>=202301],'insyu',{'tx':lambda d:d.tx},'[2023+]')
