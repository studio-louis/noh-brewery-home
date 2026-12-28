import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,os,json,glob,re
import openpyxl,xlrd
D=ROOT+'/data/kakei41'
ITEMS=['ビール','飲酒代','発泡酒','発泡酒・ビール風アルコール飲料','酒類','食料','消費支出','チューハイ・カクテル']
def norm(s): return re.sub(r'[\s　]','',str(s)) if s is not None else ''
def sheets(path):
    if path.endswith('.xlsx'):
        wb=openpyxl.load_workbook(path,read_only=True,data_only=True)
        for ws in wb.worksheets: yield ws.title,[list(r) for r in ws.iter_rows(values_only=True)]
    else:
        wb=xlrd.open_workbook(path)
        for ws in wb.sheets(): yield ws.name,[ws.row_values(i) for i in range(ws.nrows)]
def parse(path):
    res={}  # area -> item -> {measure: val}
    meta={}
    for title,rows in sheets(path):
        if not title.startswith('二人'): continue
        hi=None
        for i,r in enumerate(rows[:30]):
            nr=[norm(c) for c in r]
            if any(v.endswith('・支出金額') for v in nr): hi=i; hdr=nr; break
        if hi is None: continue
        cols=[(j,re.sub(r'^\d+','',v.split('・')[0]),v.split('・')[-1]) for j,v in enumerate(hdr) if '・' in v and v.split('・')[-1] in ('支出金額','購入数量','購入頻度')]
        c1=min(j for j,_,_ in cols)
        for r in rows[hi+1:]:
            cells=[norm(c) for c in r[:c1]]
            nm=None
            for v in reversed(cells):
                if v and not re.fullmatch(r'[\d.,\-A-Za-z]+',v) and v not in ('円','世帯','人','歳','％','10,000分比'):
                    nm=v; break
            if nm in ('集計世帯数',) :
                for j,a,ms in cols:
                    if ms=='支出金額':
                        try: meta.setdefault(a,{})['n']=float(r[j])
                        except: pass
            if nm in ITEMS:
                for j,a,ms in cols:
                    try: v=float(r[j])
                    except: v=None
                    d=res.setdefault(a,{}).setdefault(nm,{})
                    if ms not in d: d[ms]=v
    return res,meta
if __name__=='__main__':
    out={}
    for path in sorted(glob.glob(D+'/*.xls*')):
        ym=os.path.basename(path)[:6]
        try:
            res,meta=parse(path); out[ym]={'d':res,'n':meta}
        except Exception as ex:
            print(ym,'ERR',str(ex)[:80])
    json.dump(out,open(ROOT+'/data/kakei41.json','w'),ensure_ascii=False)
    print('months',len(out))
    k='202507'
    if k in out:
        d=out[k]['d']; print(len(d),list(d)[:70])
        for a in ('全国','広島市','東京都区部','那覇市','関東地方'):
            print(a,d.get(a,{}).get('ビール'),d.get(a,{}).get('飲酒代'),out[k]['n'].get(a))
