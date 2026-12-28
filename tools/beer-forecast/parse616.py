import os as _os
ROOT = _os.environ.get('BF_ROOT') or _os.path.dirname(_os.path.abspath(__file__))  # このフォルダー（tools/beer-forecast）
import sys,os,json,glob,re
import openpyxl,xlrd
D=ROOT+'/data/kakei616'
ITEMS=['消費支出','食料','酒類','ビール','発泡酒','発泡酒・ビール風アルコール飲料','チューハイ・カクテル','飲酒代','外食','一般外食']
def rows_of(path):
    if path.endswith('.xlsx'):
        wb=openpyxl.load_workbook(path,read_only=True,data_only=True)
        ws=wb.worksheets[0]
        return ws.title,[list(r) for r in ws.iter_rows(values_only=True)]
    wb=xlrd.open_workbook(path)
    ws=wb.sheet_by_index(0)
    return ws.name,[ws.row_values(i) for i in range(ws.nrows)]
def norm(s): return re.sub(r'[\s　]','',str(s)) if s is not None else ''
out={}; log=[]
for path in sorted(glob.glob(D+'/*.xls*')):
    ym=os.path.basename(path)[:6]; y=int(ym[:4]); m=int(ym[4:])
    try:
        title,rows=rows_of(path)
    except Exception as ex:
        log.append((ym,'ERR',str(ex)[:60])); continue
    hi=None
    for i,r in enumerate(rows[:40]):
        nr=[norm(c) for c in r]
        if '1日' in nr:
            hi=i; c1=nr.index('1日'); break
    if hi is None: log.append((ym,'nohdr',title)); continue
    # name column: the one immediately before 単位 or labelled 品目分類
    nr=[norm(c) for c in rows[hi]]
    namecols=[j for j,v in enumerate(nr) if v in ('品目分類','項目','用途分類')]
    rec={}
    for r in rows[hi+1:]:
        cells=[norm(c) for c in r[:c1]]
        nm=None
        for v in reversed(cells):
            if v and not re.fullmatch(r'[\d.\-A-Za-z]+',v) and v not in ('円',):
                nm=v; break
        if nm in ITEMS and nm not in rec:
            vals=[]
            for c in r[c1:c1+31]:
                try: vals.append(float(c))
                except: vals.append(None)
            rec[nm]=vals
    out[ym]={'sheet':title,'items':rec}
    miss=[k for k in ('ビール','飲酒代','酒類','食料') if k not in rec]
    if miss: log.append((ym,'missing',miss,title))
json.dump(out,open(ROOT+'/data/kakei616.json','w'),ensure_ascii=False)
print('months',len(out),'first',min(out) if out else None,'last',max(out) if out else None)
print('log',log[:12])
if out:
    k=max(out); print(k,out[k]['sheet'],{a:(b[:3]) for a,b in out[k]['items'].items()})
