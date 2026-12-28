"""見出し用の明朝（Noto Serif JP）を、ページで使う字だけに絞って woff2 にする。"""
import os,re,sys,glob,hashlib,html,io
from fontTools.ttLib import TTCollection
from fontTools import subset
HERE=os.path.dirname(os.path.abspath(__file__))
DIST=os.path.join(HERE,'dist','beer-forecast')
chars=set()
tagpat=re.compile(r'<(h1|h2|h3|summary|caption|b|strong|dd)\b[^>]*>(.*?)</\1>',re.S)
for f in glob.glob(DIST+'/**/*.html',recursive=True):
    t=open(f,encoding='utf-8').read()
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S)
    for m in tagpat.finditer(t):
        chars.update(html.unescape(re.sub(r'<[^>]+>','',m.group(2))))
    for m in re.finditer(r'class="(?:menu|plist-h|fh|lv[^"]*|reco-n|idx)"[^>]*>(.*?)</(?:nav|p|span|details)>',t,re.S):
        chars.update(html.unescape(re.sub(r'<[^>]+>','',m.group(1))))
extra='0123456789０１２３４５６７８９.,:;!?%+-−±/()（）「」『』、。・〜~℃ ＝×÷—…年月日時分曜祝月火水木金土日きょうあすあさって今夜静かな日ふだんの日やや出る日よく出る日とても出る日指数クラフトビール予報家で飲むお店で飲む平年並み最高最低実況推定降水確率約倍少なめほぼ同じ年末正月お盆大型連休父の日祝日曜ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz HIROSHIMA NOH BREWERY SAISON Pione Ale Hazy CHA IPA Mochimugi GOLD Caramel Honey Stout'
chars.update(extra)
import json
P=json.load(open(os.path.join(HERE,'params.json'),encoding='utf-8'))
for p in P['prefs']: chars.update(p['name']); chars.update(p['cap'])
for v in P['telops'].values(): chars.update(v[0])
chars={c for c in chars if c not in '\n\r\t'}
src='/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc'
ttc=TTCollection(src); face=None
for f in ttc.fonts:
    nm=f['name'].getDebugName(1)
    if nm and ' JP' in nm: face=f; break
assert face is not None
opt=subset.Options(); opt.flavor='woff2'; opt.layout_features=['palt','kern','liga']; opt.name_IDs=[1,2]; opt.notdef_outline=True; opt.desubroutinize=True
sub=subset.Subsetter(opt); sub.populate(text=''.join(sorted(chars))); sub.subset(face)
face.recalcTimestamp=False   # 同じ字なら、いつ作っても同じファイル（同じハッシュ）になるように
buf=io.BytesIO(); face.flavor='woff2'; face.save(buf); data=buf.getvalue()
os.makedirs(os.path.join(HERE,'font'),exist_ok=True)
for old in glob.glob(os.path.join(HERE,'font','*.woff2')): os.remove(old)
name='serif-'+hashlib.sha256(data).hexdigest()[:8]+'.woff2'
open(os.path.join(HERE,'font',name),'wb').write(data)
print(name,len(data),'bytes','glyph chars',len(chars))
