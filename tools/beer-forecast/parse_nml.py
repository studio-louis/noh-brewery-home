import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,re
sys.path.insert(0,ROOT)
import htmltab
names=['札幌','青森','盛岡','仙台','秋田','山形','福島','水戸','宇都宮','前橋','さいたま','千葉','東京','横浜','新潟','富山','金沢','福井','甲府','長野','岐阜','静岡','名古屋','津','大津','京都','大阪','神戸','奈良','和歌山','鳥取','松江','岡山','広島','山口','徳島','高松','松山','高知','福岡','佐賀','長崎','熊本','大分','宮崎','鹿児島','那覇','熊谷','銚子','下関']
def num(s):
    s=s.strip().replace(')','').replace(']','').replace('*','')
    try: return float(s)
    except: return None
out={}; prob=[]
for n in names:
    days=[]
    for m in range(1,13):
        h=open(ROOT+f'/data/nml/{n}_{m:02d}.html',encoding='utf-8',errors='ignore').read()
        big=max(htmltab.tables(h),key=len)
        hdr=[c[0] for c in big[0]]
        ix={k:i for i,k in enumerate(hdr)}
        def col(key):
            for i,k in enumerate(hdr):
                if key in k: return i
            return None
        cp,cm,cx,cn,cs=col('降水量'),col('平均気温'),col('最高気温'),col('最低気温'),col('日照時間')
        per=[c[0] for c in big[1]]
        if '1991' not in per[cx]: prob.append((n,m,'period',per[cx]))
        for r in big[3:]:
            c=[x[0] for x in r]
            mm=re.match(r'(\d+)日',c[0])
            if not mm: continue
            d=int(mm.group(1))
            days.append((m,d,num(c[cx]),num(c[cn]),num(c[cm]),num(c[cp]),num(c[cs])))
    if len(days)!=366: prob.append((n,'ndays',len(days)))
    if any(v is None for x in days for v in x[2:5]): prob.append((n,'missing temp'))
    out[n]=days
json.dump(out,open(ROOT+'/data/normals_daily.json','w'),ensure_ascii=False)
print('stations',len(out),'problems',prob[:10])
for n in ('札幌','東京','広島','那覇','さいたま','大津'):
    d=out[n]; g=lambda m,dd:[x for x in d if x[0]==m and x[1]==dd][0]
    print(n,'1/15',g(1,15)[2:],'8/5',g(8,5)[2:],'2/29',g(2,29)[2:5])
