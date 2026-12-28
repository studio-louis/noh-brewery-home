"""トップページ（日本語）に、クラフトビール予報への入口を足す。何度実行しても同じ結果になる。
使い方: python3 -I patch_top.py <元の index.html> <書き出し先>
足すもの: パソコンのメニュー／スマホのメニュー／フッター「知る」／よくある質問の前の案内／足りない字の補いフォント
"""
import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import top_entry as T
src, dst = sys.argv[1], sys.argv[2]
h = open(src, encoding='utf-8').read()
MARK = '<!-- beer-forecast:'
if MARK in h:
    # 入れ直せるよう、前に足した分をいったん外す
    h = re.sub(r'<!-- beer-forecast:(\w+) -->.*?<!-- /beer-forecast:\1 -->', '', h, flags=re.S)
n = 0
def wrap(key, s): return '<!-- beer-forecast:%s -->%s<!-- /beer-forecast:%s -->' % (key, s, key)
def after(anchor, add, key):
    global h, n
    assert h.count(anchor) == 1, (h.count(anchor), anchor[:80])
    h = h.replace(anchor, anchor + wrap(key, add)); n += 1
def before(anchor, add, key):
    global h, n
    assert h.count(anchor) == 1, (h.count(anchor), anchor[:80])
    h = h.replace(anchor, wrap(key, add + '\n') + anchor); n += 1
# 0) 足りない字の補いフォント（サイトのCSSのあとに置く）
faces = open(os.path.join(HERE, 'topfont', 'faces.css'), encoding='utf-8').read().strip()
m = re.search(r'<link rel="stylesheet" href="/noh-home/1/site-[0-9a-f]+\.css">', h); assert m
after(m.group(0), '<style>' + faces + '</style>', 'font')
# 1) パソコンのメニュー
after('<a href="#business">お店・法人の方へ</a>', '<a href="/beer-forecast/" data-cta="nav-forecast">%s</a>' % T.NAV, 'nav')
# 2) スマホのメニュー
after('<a href="#faq"><small>Q&amp;A</small>よくある質問</a>', '<a href="/beer-forecast/" data-cta="menu-forecast"><small>%s</small>%s</a>' % (T.MENU_EN, T.MENU), 'menu')
# 3) フッター「知る」
after('<li><a href="https://hiroshima-noh-brewery.com/beer-game/">遊べる「ビール工房」</a></li>', '<li><a href="/beer-forecast/" data-cta="footer-forecast">%s</a></li>' % T.FOOT, 'foot')
# 4) 本文：よくある質問の前に、案内を1つ
block = '''<section id="forecast" aria-labelledby="h-forecast" style="padding:clamp(72px,9vw,124px) 0;border-top:1px solid var(--hair)">
  <div class="wrap" style="display:grid;gap:20px;justify-items:start">
    <p style="margin:0;font-size:13px;letter-spacing:.2em;color:var(--sub)">%s</p>
    <h2 id="h-forecast" style="margin:0;font-weight:600;font-size:clamp(30px,4.2vw,48px);line-height:1.45;letter-spacing:.14em"><span class="ib">%s</span><span class="ib">%s</span></h2>
    <p style="margin:0;max-width:33em;line-height:2.05">%s</p>
    <a class="btn" href="/beer-forecast/" data-cta="forecast">%s</a>
  </div>
</section>''' % (T.LABEL, T.H2[0], T.H2[1], ''.join('<span class="ib">%s</span>' % c for c in T.P_CHUNKS), T.BTN)
assert h.count('<section class="faq"') == 1
before('<section class="faq"', block, 'block')
open(dst, 'w', encoding='utf-8', newline='\n').write(h); print('patched', n)
