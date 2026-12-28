import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import openpyxl,json,re
PA={'北海道':(29.6,12.2,85.1),'青森':(25.4,13.4,95.7),'岩手':(28.8,10.5,89.6),'宮城':(22.7,8.5,78.0),'秋田':(21.5,10.6,85.1),'山形':(21.5,8.8,76.0),'福島':(20.9,9.9,75.7),'茨城':(18.3,8.2,67.4),'栃木':(18.0,7.5,66.3),'群馬':(17.8,8.3,63.6),'埼玉':(15.8,8.7,62.5),'新潟':(22.8,10.4,82.6),'長野':(22.8,8.1,74.9),'千葉':(16.5,8.2,63.1),'東京':(36.5,9.5,98.6),'神奈川':(20.4,7.3,66.5),'山梨':(22.7,8.3,76.6),'富山':(25.8,14.5,94.1),'石川':(28.3,8.6,81.4),'福井':(20.0,7.7,68.7),'岐阜':(17.4,7.4,66.2),'静岡':(18.4,7.9,63.6),'愛知':(19.5,7.3,62.9),'三重':(17.5,7.8,66.4),'滋賀':(13.2,6.1,54.1),'京都':(24.3,9.4,75.8),'大阪':(25.6,10.9,81.1),'兵庫':(20.4,10.1,68.8),'奈良':(16.2,8.5,60.3),'和歌山':(18.4,13.7,77.0),'鳥取':(21.7,10.6,78.3),'島根':(20.0,9.1,73.4),'岡山':(15.5,8.9,61.2),'広島':(20.9,10.8,74.6),'山口':(19.7,12.5,73.0),'徳島':(18.4,11.8,67.6),'香川':(19.7,10.1,68.9),'愛媛':(18.8,11.7,68.7),'高知':(24.0,20.2,88.5),'福岡':(21.6,9.8,73.2),'佐賀':(19.7,11.1,71.4),'長崎':(19.7,10.9,71.4),'熊本':(19.9,11.8,76.4),'大分':(20.9,10.8,75.1),'宮崎':(25.2,13.3,92.7),'鹿児島':(17.0,11.2,81.6)}
wb=openpyxl.load_workbook(ROOT+'/data/nta/suryo2024.xlsx',read_only=True,data_only=True)
ws=wb['(3)都道府県別の販売（消費）数量']
rows=[r for r in ws.iter_rows(values_only=True)]
hdr=[' '.join(str(v).replace('\n','') for v in r if v is not None) for r in rows[3:9]]
vol={}
for r in rows:
    cells=[v for v in r if v is not None]
    names=[str(v).replace(' ','').replace('　','') for v in cells if isinstance(v,str)]
    nums=[v for v in cells if isinstance(v,(int,float))]
    for n in names:
        k=n
        if k in PA or k in ('沖縄','北海道'):
            if len(nums)>=15: vol[k]=nums[:15]
if __name__=='__main__':
    for h in hdr: print('HDR',h[:300])
    bad=0
    for k,(b,hp,t) in PA.items():
        v=vol[k]; beer=v[5]; hap=v[10]; tot=v[14]
        a1=beer/b; a2=tot/t; a3=hap/hp
        d=abs(a1-a2)/a2; d3=abs(a3-a2)/a2
        flag='' if d<0.004 and d3<0.012 else '  <<< CHECK'
        if flag: bad+=1
        print(f'{k} beer{beer} tot{tot} adult≈{a2:.0f}k d_beer={d*100:.2f}% d_hap={d3*100:.2f}%{flag}')
    print('bad',bad,'okinawa',vol.get('沖縄'))
    json.dump({'per_adult':PA,'vol':vol},open(ROOT+'/data/nta/nta_pref.json','w'),ensure_ascii=False)
