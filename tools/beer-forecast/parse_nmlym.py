import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,json,re
sys.path.insert(0,ROOT)
import htmltab
caps=['札幌','青森','盛岡','仙台','秋田','山形','福島','水戸','宇都宮','前橋','さいたま','千葉','東京','横浜','新潟','富山','金沢','福井','甲府','長野','岐阜','静岡','名古屋','津','大津','京都','大阪','神戸','奈良','和歌山','鳥取','松江','岡山','広島','山口','徳島','高松','松山','高知','福岡','佐賀','長崎','熊本','大分','宮崎','鹿児島','那覇']
def num(s):
    s=re.sub(r'[\)\]\*\s]','',s)
    try: return float(s)
    except: return None
def table(n,v):
    h=open(ROOT+f'/data/nmlym/{n}_{v}.html',encoding='utf-8',errors='ignore').read()
    return max(htmltab.tables(h),key=len)
def flat_header(big):
    # build flattened column labels by walking header rows with col/row spans
    hdr_rows=[]
    for r in big:
        if r and r[0][0] in ('統計期間',): break
        hdr_rows.append(r)
    ncol=sum(c[1] for c in hdr_rows[0])
    grid=[[None]*ncol for _ in hdr_rows]
    for i,r in enumerate(hdr_rows):
        j=0
        for txt,cs,rs in r:
            while j<ncol and grid[i][j] is not None: j+=1
            for a in range(rs):
                for b in range(cs):
                    if i+a<len(grid) and j+b<ncol: grid[i+a][j+b]=txt
            j+=cs
    return ['|'.join(str(grid[i][j]) for i in range(len(grid)) if grid[i][j]) for j in range(ncol)]
out={}; prob=[]
AMD={'さいたま','大津'}
for n in caps:
    rec={}
    if n in AMD:
        for v in ('a1','a2','p'):
            big=table(n,v)
            rows={r[0][0]:[c[0] for c in r] for r in big if r and re.fullmatch(r'(\d+月|年)',r[0][0])}
            g=lambda j:[num(rows[f'{m}月'][j]) for m in range(1,13)]+[num(rows['年'][j])]
            if v=='a1': rec['rain1']=g(2)
            elif v=='a2': rec['d25']=g(9); rec['d30']=g(10); rec['d35']=g(11)
            else:
                lab=[c[0] for c in big[0]]
                rec['prec']=g(lab.index('降水量(mm)')); rec['tmean']=g(lab.index('平均気温(℃)')); rec['tmax']=g(lab.index('日最高気温(℃)')); rec['sun']=g(lab.index('日照時間(時間)'))
        out[n]=rec; continue
    for v in ('a1','a2','p'):
        big=table(n,v); labels=flat_header(big)
        rows={r[0][0]:[c[0] for c in r] for r in big if r and re.fullmatch(r'(\d+月|年)',r[0][0])}
        def col(*keys):
            for j,l in enumerate(labels):
                if all(k in l for k in keys): return j
            return None
        if v=='a1':
            j=col('降水量','1.0mm')
            rec['rain1']=[num(rows[f'{m}月'][j]) for m in range(1,13)]+[num(rows['年'][j])]
        elif v=='a2':
            for key,lab in (('d25','≧25.0℃'),('d30','≧30.0℃'),('d35','≧35.0℃')):
                js=[j for j,l in enumerate(labels) if '日最高' in l and lab in l]
                rec[key]=[num(rows[f'{m}月'][js[0]]) for m in range(1,13)]+[num(rows['年'][js[0]])]
        else:
            jt=[j for j,l in enumerate(labels) if l.startswith('気温|平均')]
            jx=[j for j,l in enumerate(labels) if l.startswith('気温|日最高')]
            jp=[j for j,l in enumerate(labels) if l.startswith('降水量|合計')]
            js=[j for j,l in enumerate(labels) if l.startswith('日照時間')]
            rec['tmean']=[num(rows[f'{m}月'][jt[0]]) for m in range(1,13)]+[num(rows['年'][jt[0]])]
            rec['tmax']=[num(rows[f'{m}月'][jx[0]]) for m in range(1,13)]+[num(rows['年'][jx[0]])]
            rec['prec']=[num(rows[f'{m}月'][jp[0]]) for m in range(1,13)]+[num(rows['年'][jp[0]])]
            rec['sun']=[num(rows[f'{m}月'][js[0]]) for m in range(1,13)]+[num(rows['年'][js[0]])]
    out[n]=rec
json.dump(out,open(ROOT+'/data/normals_monthly.json','w'),ensure_ascii=False)
print('problems',prob[:6])
for n in ('札幌','東京','広島','那覇','さいたま','大津'):
    r=out[n]; print(n,'rain1 yr',r.get('rain1',[None])[-1],'d30 yr',r.get('d30',[None])[-1],'d35 yr',r.get('d35',[None])[-1],'tmax Aug',r['tmax'][7],'tmean yr',r['tmean'][-1],'prec yr',r['prec'][-1])
miss=[(n,k) for n in out for k in ('rain1','d25','d30','d35','tmean','tmax','prec','sun') if k not in out[n] or any(x is None for x in out[n][k])]
print('missing',miss[:12])
