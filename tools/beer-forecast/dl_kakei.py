import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import re,sys,time,os,subprocess,json
sys.path.insert(0,ROOT)
import estat_list as E
BASE=ROOT+'/data'
want={'6-16':'kakei616','4-1':'kakei41','5-1':'kakei51'}
only=set(sys.argv[3].split(',')) if len(sys.argv)>3 else set(want)
y0,m0=map(int,sys.argv[1].split('-')); y1,m1=map(int,sys.argv[2].split('-'))
idx_path=BASE+'/kakei_index.json'
idx=json.load(open(idx_path)) if os.path.exists(idx_path) else {}
y,m=y0,m0
while (y,m)<=(y1,m1):
    key='%04d%02d'%(y,m)
    need=[t for t in want if t in only and not (os.path.exists(f'{BASE}/{want[t]}/{key}.xlsx') or os.path.exists(f'{BASE}/{want[t]}/{key}.xls'))]
    if need:
        try:
            h=E.list_tables(y,m); rows=E.parse(h)
            found={}
            for r in rows:
                mm=re.search(r'表番号 (\S+)',r[0])
                if mm and mm.group(1) in want and r[1]:
                    # 4-1 appears in both 用途分類(1-1) no; ensure first occurrence only
                    found.setdefault(mm.group(1), r[1][0][0])
            idx[key]=found
            for t in need:
                if t not in found: print(key,t,'NOT FOUND',flush=True); continue
                out=f'{BASE}/{want[t]}/{key}.xlsx'
                url=f'https://www.e-stat.go.jp/stat-search/file-download?statInfId={found[t]}&fileKind=0'
                subprocess.run(['curl','-s','-m','180','-A','Mozilla/5.0','-o',out+'.part',url])
                sz=os.path.getsize(out+'.part') if os.path.exists(out+'.part') else 0
                head=open(out+'.part','rb').read(4) if sz else b''
                if sz>20000 and head[:2]==b'PK': os.rename(out+'.part',out)
                elif sz>20000 and head==b'\xd0\xcf\x11\xe0': os.rename(out+'.part',out[:-1])
                else: print(key,t,'BAD',sz,head,flush=True)
                time.sleep(0.4)
        except Exception as ex:
            print(key,'ERR',ex,flush=True)
        json.dump(idx,open(idx_path,'w'))
        time.sleep(0.4)
    m+=1
    if m>12: y+=1; m=1
print('done',flush=True)
