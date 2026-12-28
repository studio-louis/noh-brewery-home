import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import json,subprocess,time,os,sys
ST=json.load(open(ROOT+'/data/stations_etrn.json',encoding='utf-8'))
BASE=ROOT+'/data'
def get(url,out):
    if os.path.exists(out) and os.path.getsize(out)>3000: return
    for k in range(3):
        subprocess.run(['curl','-s','-m','60','-o',out+'.part',url])
        if os.path.exists(out+'.part') and os.path.getsize(out+'.part')>3000:
            os.rename(out+'.part',out); break
        time.sleep(2)
    else:
        print('FAIL',url,flush=True)
    time.sleep(0.15)
mode=sys.argv[1]
caps=['札幌','青森','盛岡','仙台','秋田','山形','福島','水戸','宇都宮','前橋','さいたま','千葉','東京','横浜','新潟','富山','金沢','福井','甲府','長野','岐阜','静岡','名古屋','津','大津','京都','大阪','神戸','奈良','和歌山','鳥取','松江','岡山','広島','山口','徳島','高松','松山','高知','福岡','佐賀','長崎','熊本','大分','宮崎','鹿児島','那覇']
extra=['熊谷','銚子','下関']
reg=['札幌','仙台','東京','新潟','名古屋','大阪','広島','高松','福岡','那覇']
if mode=='nml':
    for n in caps+extra:
        prec,typ,blk=ST[n][0],ST[n][1],ST[n][2]
        pg='nml_sfc_d.php' if typ=='s' else 'nml_amd_d.php'
        for m in range(1,13):
            get(f'https://www.data.jma.go.jp/stats/etrn/view/{pg}?prec_no={prec}&block_no={blk}&year=&month={m}&day=&view=',f'{BASE}/nml/{n}_{m:02d}.html')
elif mode=='obsd':
    for n in reg:
        prec,typ,blk=ST[n][0],ST[n][1],ST[n][2]
        for y in range(2019,2027):
            for m in range(1,13):
                if (y,m)>(2026,11): continue
                get(f'https://www.data.jma.go.jp/stats/etrn/view/daily_s1.php?prec_no={prec}&block_no={blk}&year={y}&month={m}&day=&view=',f'{BASE}/obsd/{n}_{y}{m:02d}.html')
elif mode=='obsm':
    for n in caps:
        prec,typ,blk=ST[n][0],ST[n][1],ST[n][2]
        pg='monthly_s1.php' if typ=='s' else 'monthly_a1.php'
        for y in range(2019,2027):
            get(f'https://www.data.jma.go.jp/stats/etrn/view/{pg}?prec_no={prec}&block_no={blk}&year={y}&month=&day=&view=',f'{BASE}/obsm/{n}_{y}.html')
print('done',mode,flush=True)
