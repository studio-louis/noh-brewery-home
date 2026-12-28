import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import json,subprocess,time,os
ST=json.load(open(ROOT+'/data/stations_etrn.json',encoding='utf-8'))
caps=['札幌','青森','盛岡','仙台','秋田','山形','福島','水戸','宇都宮','前橋','さいたま','千葉','東京','横浜','新潟','富山','金沢','福井','甲府','長野','岐阜','静岡','名古屋','津','大津','京都','大阪','神戸','奈良','和歌山','鳥取','松江','岡山','広島','山口','徳島','高松','松山','高知','福岡','佐賀','長崎','熊本','大分','宮崎','鹿児島','那覇']
for n in caps:
    prec,typ,blk=ST[n][0],ST[n][1],ST[n][2]
    pg='nml_sfc_ym.php' if typ=='s' else 'nml_amd_ym.php'
    for v in ('','a1','a2'):
        out=ROOT+f'/data/nmlym/{n}_{v or "p"}.html'
        if os.path.exists(out) and os.path.getsize(out)>3000: continue
        subprocess.run(['curl','-s','-m','60','-o',out,f'https://www.data.jma.go.jp/stats/etrn/view/{pg}?prec_no={prec}&block_no={blk}&year=&month=&day=&view={v}'])
        time.sleep(0.2)
print('done')
