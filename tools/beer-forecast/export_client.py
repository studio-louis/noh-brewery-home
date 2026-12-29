import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,math,datetime,random
sys.path.insert(0,ROOT)
import engine,prefs
P=json.load(open(ROOT+'/out/params_full.json',encoding='utf-8'))
ST=json.load(open(ROOT+'/data/stations_etrn.json',encoding='utf-8'))
N=json.load(open(ROOT+'/data/normals_daily.json',encoding='utf-8'))
E=engine.Engine(P)
CAP={'北海道':'札幌','青森県':'青森','岩手県':'盛岡','宮城県':'仙台','秋田県':'秋田','山形県':'山形','福島県':'福島','茨城県':'水戸','栃木県':'宇都宮','群馬県':'前橋','埼玉県':'さいたま','千葉県':'千葉','東京都':'東京','神奈川県':'横浜','新潟県':'新潟','富山県':'富山','石川県':'金沢','福井県':'福井','山梨県':'甲府','長野県':'長野','岐阜県':'岐阜','静岡県':'静岡','愛知県':'名古屋','三重県':'津','滋賀県':'大津','京都府':'京都','大阪府':'大阪','兵庫県':'神戸','奈良県':'奈良','和歌山県':'和歌山','鳥取県':'鳥取','島根県':'松江','岡山県':'岡山','広島県':'広島','山口県':'山口','徳島県':'徳島','香川県':'高松','愛媛県':'松山','高知県':'高知','福岡県':'福岡','佐賀県':'佐賀','長崎県':'長崎','熊本県':'熊本','大分県':'大分','宮崎県':'宮崎','鹿児島県':'鹿児島','沖縄県':'那覇'}
REGION={'北海道・東北':[1,2,3,4,5,6,7],'関東':[8,9,10,11,12,13,14],'中部':[15,16,17,18,19,20,21,22,23],'近畿':[24,25,26,27,28,29,30],'中国':[31,32,33,34,35],'四国':[36,37,38,39],'九州・沖縄':[40,41,42,43,44,45,46,47]}
WAREA={'saitama':1,'yamaguchi':1}          # short-term weather area index containing the capital
WKPOINT={'saitama':'熊谷','chiba':'銚子','yamaguchi':'下関'}  # weekly temperature point when it is not the capital
DAYS=[31,29,31,30,31,30,31,31,30,31,30,31]
def grid(st):
    g=[[None]*DAYS[m] for m in range(12)]
    for (m,d,tx,tn,tm,pr,sun) in N[st]: g[m-1][d-1]=tx
    return g
def days(a,b):
    d=a
    while d<=b:
        yield d; d+=datetime.timedelta(1)
def main():
    C=dict(v=P['version'],knotT=P['knotT'],knots=P['knots'],groups=P['groups'],tnat=P['tnat'],rnat=P['rnat'])
    for k in ('beer','out'):
        C[k]={x:P[k][x] for x in ('dow','hol_wd','prehol','ren','fathers_sun','fathers_sat','special','group','dom','base','bT','bT26','rho')}
    C['holidays']=[h for h in P['holidays'] if '2026-12-01'<=h<='2029-12-31']
    C['prefs']=[]
    for jis,slug,name,code in prefs.PREFS:
        st=CAP[name]
        fc=json.load(open(ROOT+f'/site/test/fixtures/jmafc/{code}.json',encoding='utf-8'))
        # amedas code of the capital point from short-term temps list
        am=None
        for a in fc[0]['timeSeries'][2]['areas']:
            if a['area']['name']==st: am=a['area']['code']
        wk0=fc[1]['timeSeries'][1]['areas'][0]['area']['name']
        assert am, (name,st)
        assert (wk0==st) or WKPOINT.get(slug)==wk0, (name,wk0)
        s=P['pref'][slug]
        vals=[math.exp(E.base('beer',d)+E.cal('beer',d)+E.weather('beer',d,s['tx'][d.month-1][d.day-1],s['rain'][d.month-1])) for d in days(datetime.date(2025,1,1),datetime.date(2028,12,31))]
        norm=math.log(sum(vals)/len(vals))
        rec=dict(jis=jis,slug=slug,name=name,cap=st,office=code,wa=WAREA.get(slug,0),am=am,lat=round(ST[st][3],3),lon=round(ST[st][4],3),
                 tx=s['tx'],rain=s['rain'],norm=round(norm,6),region=[r for r,v in REGION.items() if jis in v][0])
        if slug in WKPOINT: rec['wk']=dict(name=WKPOINT[slug],tx=grid(WKPOINT[slug]))
        C['prefs'].append(rec)
    C['out']['norm']=P['out']['norm']; C['beer']['norm']=P['beer']['norm']
    for k in ('beer','out'):
        vv=[math.exp(E.cal(k,d)) for d in days(datetime.date(2025,1,1),datetime.date(2028,12,31))]
        C[k]['calmean']=round(math.log(sum(vv)/len(vv)),6)
    tel=json.load(open(ROOT+'/data/jma_telops.json',encoding='utf-8'))
    C['telops']={c:[json.loads('"'+v[3]+'"'),v[2]] for c,v in tel.items()}
    json.dump(C,open(ROOT+'/site/params.json','w'),ensure_ascii=False,separators=(',',':'))
    import os; print('params.json bytes',os.path.getsize(ROOT+'/site/params.json'))
    # test vectors for the JS engine
    random.seed(7); tv=[]
    for i in range(600):
        p=random.choice(C['prefs']); d=datetime.date(2026,12,1)+datetime.timedelta(random.randint(0,1100))
        T=round(random.uniform(-5,39),1) if random.random()<0.8 else None
        pr=round(random.random(),2) if random.random()<0.8 else None
        e_b=E.base('beer',d)+E.cal('beer',d)+E.weather('beer',d,T,pr)
        if T is None:  # climatology
            Tn=p['tx'][d.month-1][d.day-1]; e_b=E.base('beer',d)+E.cal('beer',d)+E.weather('beer',d,Tn,pr if pr is not None else p['rain'][d.month-1])
        elif pr is None:
            e_b=E.base('beer',d)+E.cal('beer',d)+E.weather('beer',d,T,p['rain'][d.month-1])
        ib=100*math.exp(e_b-p['norm']); io=100*math.exp(E.base('out',d)+E.cal('out',d)-P['out']['norm'])
        tv.append(dict(slug=p['slug'],date=d.isoformat(),T=T,pr=pr,beer=ib,out=io,base=E.base('beer',d),cal=E.cal('beer',d)))
    json.dump(tv,open(ROOT+'/site/test/vectors.json','w'))
    print('vectors',len(tv),'sample',tv[0])
    print('telops sample',list(C['telops'].items())[:3])
main()
