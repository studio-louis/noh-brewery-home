import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,math,datetime,collections
sys.path.insert(0,ROOT)
import engine,prefs
P=json.load(open(ROOT+'/out/params_full.json',encoding='utf-8'))
C=json.load(open(ROOT+'/site/params.json',encoding='utf-8'))
META=json.load(open(ROOT+'/out/model_meta.json',encoding='utf-8'))
NM=json.load(open(ROOT+'/data/normals_monthly.json',encoding='utf-8'))
RANK=json.load(open(ROOT+'/data/rank/rank.json',encoding='utf-8'))
NTA=json.load(open(ROOT+'/data/nta/nta_pref.json',encoding='utf-8'))
E=engine.Engine(P)
BY={p['slug']:p for p in C['prefs']}
WD='月火水木金土日'
def days(a,b):
    d=a
    while d<=b:
        yield d; d+=datetime.timedelta(1)
def idx(kind,slug,d,T=None,pr=None):
    p=BY[slug]
    if kind=='out': return 100*math.exp(E.base('out',d)+E.cal('out',d)-P['out']['norm'])
    T=p['tx'][d.month-1][d.day-1] if T is None else T
    pr=p['rain'][d.month-1] if pr is None else pr
    return 100*math.exp(E.base('beer',d)+E.cal('beer',d)+E.weather('beer',d,T,pr)-p['norm'])
def level(v):
    for i,t in enumerate((75,95,120,160)):
        if v<t: return i+1
    return 5
CITY={'北海道':'札幌市','青森県':'青森市','岩手県':'盛岡市','宮城県':'仙台市','秋田県':'秋田市','山形県':'山形市','福島県':'福島市','茨城県':'水戸市','栃木県':'宇都宮市','群馬県':'前橋市','埼玉県':'さいたま市','千葉県':'千葉市','東京都':'東京都区部','神奈川県':'横浜市','新潟県':'新潟市','富山県':'富山市','石川県':'金沢市','福井県':'福井市','山梨県':'甲府市','長野県':'長野市','岐阜県':'岐阜市','静岡県':'静岡市','愛知県':'名古屋市','三重県':'津市','滋賀県':'大津市','京都府':'京都市','大阪府':'大阪市','兵庫県':'神戸市','奈良県':'奈良市','和歌山県':'和歌山市','鳥取県':'鳥取市','島根県':'松江市','岡山県':'岡山市','広島県':'広島市','山口県':'山口市','徳島県':'徳島市','香川県':'高松市','愛媛県':'松山市','高知県':'高知市','福岡県':'福岡市','佐賀県':'佐賀市','長崎県':'長崎市','熊本県':'熊本市','大分県':'大分市','宮崎県':'宮崎市','鹿児島県':'鹿児島市','沖縄県':'那覇市'}
def main():
    F={}
    b=P['beer']; o=P['out']; ex=math.exp
    F['model']=dict(
        beer=dict(n=META['beer']['n'],r2=META['beer']['r2'],period='2019年1月〜2026年10月',dow=[ex(x) for x in b['dow']],hol=ex(b['hol_wd']),prehol=ex(b['prehol']),ren=ex(b['ren'][1]),fathers=ex(b['fathers_sun']),fathers_sat=ex(b['fathers_sat']),
                  pT=b['bT']*100,pT26=(b['bT']+b['bT26'])*100,rain=(ex(b['rho'])-1)*100,dom={str(i+1):(ex(v)-1)*100 for i,v in enumerate(b['dom'])},t=META['beer']['t']),
        out=dict(n=META['out']['n'],r2=META['out']['r2'],period='2023年1月〜2026年10月',dow=[ex(x) for x in o['dow']],hol=ex(o['hol_wd']),prehol=ex(o['prehol']),ren=ex(o['ren'][2]),dom={str(i+1):(ex(v)-1)*100 for i,v in enumerate(o['dom'])},t=META['out']['t']),
        holdout=META['holdout'])
    # national-normal 2027
    nat={}
    for kind in ('beer','out'):
        v=[(d,100*math.exp(E.base(kind,d)+E.cal(kind,d)+(E.weather(kind,d,E.tnat(d),P['rnat'][d.month-1]) if kind=='beer' else 0)-P[kind]['norm'])) for d in days(datetime.date(2027,1,1),datetime.date(2027,12,31))]
        bym=collections.defaultdict(list); byw=collections.defaultdict(list)
        for d,x in v: bym[d.month].append(x); byw[d.weekday()].append(x)
        nat[kind]=dict(month=[sum(bym[m])/len(bym[m]) for m in range(1,13)],dow=[sum(byw[w])/len(byw[w]) for w in range(7)],
            top=[(d.isoformat(),WD[d.weekday()],x) for d,x in sorted(v,key=lambda t:-t[1])[:10]],low=[(d.isoformat(),WD[d.weekday()],x) for d,x in sorted(v,key=lambda t:t[1])[:5]],
            n160=sum(1 for d,x in v if x>=160),n120=sum(1 for d,x in v if x>=120),n75=sum(1 for d,x in v if x<75),min=min(x for d,x in v),max=max(x for d,x in v))
    F['nat2027']=nat
    # prefectures
    beer_amt=RANK['ビール_金額']; beer_qty=RANK['ビール_数量']; ins=RANK['飲酒代_金額']; hap=RANK['発泡酒_金額']
    def rank_of(lst,city):
        cities=[x for x in lst if x[0]!='全国']
        for i,(n,v) in enumerate(cities):
            if n==city: return i+1,v,len(cities)
        return None,None,len(cities)
    pa=NTA['per_adult']; pa_sorted=sorted(pa.items(),key=lambda t:-t[1][0]); pa_rank={k:i+1 for i,(k,v) in enumerate(pa_sorted)}
    F['pref']={}
    for jis,slug,name,code in prefs.PREFS:
        p=BY[slug]; st=p['cap']; nm=NM[st]
        mm=collections.defaultdict(list); om=collections.defaultdict(list)
        for d in days(datetime.date(2025,1,1),datetime.date(2028,12,31)):
            mm[d.month].append(idx('beer',slug,d))
        month=[sum(mm[m])/len(mm[m]) for m in range(1,13)]
        y27=[(d,idx('beer',slug,d)) for d in days(datetime.date(2027,1,1),datetime.date(2027,12,31))]
        city=CITY[name]; short=name[:-1] if name!='北海道' else name
        r1=rank_of(beer_amt,city); r2=rank_of(beer_qty,city); r3=rank_of(ins,city); r4=rank_of(hap,city)
        # hot-day example: mid-August normal vs +5C
        d8=datetime.date(2027,8,4); tn=p['tx'][7][3]
        F['pref'][slug]=dict(jis=jis,name=name,short=short,cap=st,city=city,region=p['region'],
            month=month,best=month.index(max(month))+1,worst=month.index(min(month))+1,summer=(month[6]+month[7])/2,winter=(month[0]+month[1])/2,
            n160=sum(1 for d,x in y27 if x>=160),n120=sum(1 for d,x in y27 if x>=120),n75=sum(1 for d,x in y27 if x<75),
            tmean=nm['tmean'][12],tmax_aug=nm['tmax'][7],tmax_jan=nm['tmax'][0],tmax_m=nm['tmax'][:12],prec=nm['prec'][12],rain1=nm['rain1'][12],rain1_m=nm['rain1'][:12],d25=nm['d25'][12],d30=nm['d30'][12],d35=nm['d35'][12],sun=nm['sun'][12],
            beer_amt=r1,beer_qty=r2,insyu=r3,hap=r4,
            nta_beer=(pa[short][0] if short in pa else None),nta_rank=(pa_rank.get(short)),nta_total=(pa[short][2] if short in pa else None),nta_hap=(pa[short][1] if short in pa else None),
            hot5=(idx('beer',slug,d8,tn+5)/idx('beer',slug,d8,tn)-1)*100,tn_aug4=tn,wk=p.get('wk',{}).get('name'))
    F['rank']=dict(beer_amt=beer_amt,beer_qty=beer_qty,insyu=ins,hap=hap,nta=[(k,v[0],v[1],v[2]) for k,v in pa_sorted],nta_avg=(22.5,9.4,74.8))
    json.dump(F,open(ROOT+'/site/facts.json','w'),ensure_ascii=False,default=float)
    m=F['model']
    print('beer dow',[round(x,2) for x in m['beer']['dow']],'hol',round(m['beer']['hol'],2),'prehol',round(m['beer']['prehol'],2),'fathers',round(m['beer']['fathers'],2),'pT',round(m['beer']['pT'],2),'pT26',round(m['beer']['pT26'],2),'rain',round(m['beer']['rain'],1),'t',{k:round(v,1) for k,v in m['beer']['t'].items()})
    print('out dow',[round(x,2) for x in m['out']['dow']],'hol',round(m['out']['hol'],2),'prehol',round(m['out']['prehol'],2))
    print('dom beer',{k:round(v) for k,v in m['beer']['dom'].items() if abs(v)>=5})
    for kind in ('beer','out'):
        n=nat[kind]; print(kind,'month',[round(x) for x in n['month']],'dow',[round(x) for x in n['dow']],'n160',n['n160'],'n120',n['n120'],'n75',n['n75'],'range',round(n['min']),round(n['max'])); print('  top',[(a[5:],w,round(x)) for a,w,x in n['top']])
    h=F['pref']['hiroshima']; print('hiroshima',{k:(round(v,1) if isinstance(v,float) else v) for k,v in h.items() if k not in ('month','tmax_m','rain1_m')}); print(' month',[round(x) for x in h['month']])
    hk=F['pref']['hokkaido']; ok=F['pref']['okinawa']; print('hokkaido month',[round(x) for x in hk['month']],'hot5',round(hk['hot5'],1),'| okinawa',[round(x) for x in ok['month']],'nta',ok['nta_beer'])
main()
