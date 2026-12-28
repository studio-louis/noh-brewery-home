import re,html
def tables(h):
    out=[]
    for t in re.findall(r'<table[^>]*>(.*?)</table>',h,flags=re.S):
        rows=[]
        for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',t,flags=re.S):
            cells=re.findall(r'<t[hd]([^>]*)>(.*?)</t[hd]>',tr,flags=re.S)
            row=[]
            for attr,c in cells:
                txt=re.sub(r'<[^>]+>','',c); txt=html.unescape(txt).strip()
                cs=re.search(r'colspan="?(\d+)',attr); rs=re.search(r'rowspan="?(\d+)',attr)
                row.append((txt,int(cs.group(1)) if cs else 1,int(rs.group(1)) if rs else 1))
            rows.append(row)
        out.append(rows)
    return out
