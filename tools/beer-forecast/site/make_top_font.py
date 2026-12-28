"""トップページの書体（Noto Sans JP / Noto Serif JP の絞り込み版）に入っていない字だけを、
同じ書体の元ファイルから切り出して、補いの woff2 を作る。出力: topfont/top-sans-*.woff2, top-serif-*.woff2 と topfont/faces.css
使い方: python3 -I make_top_font.py <トップページのフォントがあるフォルダ> <元のNoto Sans JP可変フォント> <元のNoto Serif JP可変フォント>
"""
import os, sys, io, glob, hashlib
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import instancer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import top_entry as T
fontdir, src_sans, src_serif = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = os.path.join(HERE, 'topfont'); os.makedirs(OUT, exist_ok=True)
for old in glob.glob(os.path.join(OUT, '*')): os.remove(old)
def site_font(prefix):
    fs = sorted(glob.glob(os.path.join(fontdir, prefix + '-*.woff2'))); assert len(fs) == 1, fs
    return fs[0]
def make(kind, text, src, family):
    site = TTFont(site_font(kind))
    have = set(site.getBestCmap().keys())
    axes = {a.axisTag: (a.minValue, a.maxValue) for a in site['fvar'].axes}
    lo, hi = axes['wght']
    miss = sorted({ord(c) for c in text if c.strip() and ord(c) not in have})
    if not miss: return None
    f = TTFont(src, recalcTimestamp=False)
    cm = f.getBestCmap(); assert all(u in cm for u in miss), [hex(u) for u in miss if u not in cm]
    opt = subset.Options(); opt.layout_features = ['palt', 'kern', 'locl', 'ccmp']; opt.name_IDs = [1, 2]; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(unicodes=miss); s.subset(f)
    f.recalcTimestamp = False
    tmp = io.BytesIO(); f.save(tmp); tmp.seek(0); f = TTFont(tmp, recalcTimestamp=False)      # 先に字を絞り、あとで太さの幅をトップページの書体に合わせる
    f = instancer.instantiateVariableFont(f, {'wght': (lo, hi)})
    f.recalcTimestamp = False   # 同じ字なら、いつ作っても同じファイルになるように
    f.flavor = 'woff2'; buf = io.BytesIO(); f.save(buf); data = buf.getvalue()
    name = 'top-%s-%s.woff2' % (kind, hashlib.sha256(data).hexdigest()[:8])
    open(os.path.join(OUT, name), 'wb').write(data)
    rng = ','.join('U+%04X' % u for u in miss)
    css = "@font-face{font-family:'%s';src:url(/beer-forecast/font/%s) format('woff2');font-weight:%d %d;font-display:swap;unicode-range:%s}" % (family, name, lo, hi, rng)
    print(kind, name, len(data), 'bytes', ''.join(chr(u) for u in miss), 'wght', lo, hi)
    return css
faces = [x for x in (make('sans', T.SANS_TEXT, src_sans, 'Noto Sans JP'), make('serif', T.SERIF_TEXT, src_serif, 'Noto Serif JP')) if x]
open(os.path.join(OUT, 'faces.css'), 'w', encoding='utf-8', newline='\n').write(''.join(faces))
print(''.join(faces))
