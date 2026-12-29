"""共通の部品：ヘッダー・フッター・アイコン・グラフ（SVG）。"""
import html, math, json

SITE = 'https://hiroshima-noh-brewery.com'
ROOT = SITE + '/beer-forecast/'
UPDATED = '2026-12-29'
UPDATED_JA = '2026年12月29日'
MODEL_DATE = '2026-12-29'       # 計算の式と係数を作った日
LV = ['', '静かな日', 'ふだんの日', 'やや出る日', 'よく出る日', 'とても出る日']
LV_RANGE = ['', '75未満', '75〜94', '95〜119', '120〜159', '160以上']
WD = '月火水木金土日'
OEM_URL = SITE + '/%e3%82%aa%e3%83%aa%e3%82%b8%e3%83%8a%e3%83%ab%e3%82%af%e3%83%a9%e3%83%95%e3%83%88%e3%83%93%e3%83%bc%e3%83%ab%e3%82%92%e4%bd%9c%e3%82%8a%e3%81%be%e3%81%9b%e3%82%93%e3%81%8b%ef%bc%9f/'
KOCCHAN_URL = SITE + '/news/%e9%89%84%e6%9d%bf%e5%b1%85%e9%85%92%e5%b1%8b%e5%ba%97%e3%82%aa%e3%83%bc%e3%83%97%e3%83%b3%e3%80%8chiroshima-noh-beer-%e3%81%93%e3%81%a3%e3%81%a1%e3%82%83%e3%82%93%e6%89%80%e3%80%8d/'
BLOG_URL = SITE + '/%e3%83%96%e3%83%ad%e3%82%b0%e4%b8%80%e8%a6%a7%e3%83%9a%e3%83%bc%e3%82%b8/'


def esc(s):
    return html.escape(str(s), quote=True)


def level(v):
    for i, t in enumerate((75, 95, 120, 160)):
        if v < t:
            return i + 1
    return 5


def n1(v):
    return ('%.1f' % v).replace('-', '−')


def yen(v):
    return '{:,}'.format(int(round(v)))


ICONS = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>
<symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M5.5 18.5l1.7-1.7M16.8 7.2l1.7-1.7"/></symbol>
<symbol id="i-cloud" viewBox="0 0 24 24"><path d="M7.2 18h9.6a3.7 3.7 0 0 0 .5-7.37 5.3 5.3 0 0 0-10.2-1.1A4.3 4.3 0 0 0 7.2 18z"/></symbol>
<symbol id="i-suncloud" viewBox="0 0 24 24"><path d="M4.6 10.4a3.7 3.7 0 1 1 6.9-2.3M8 2.2v1.7M2.2 8h1.7M3.9 3.9l1.2 1.2M12.1 3.9l-1.2 1.2"/><path d="M9.8 20h8a3.2 3.2 0 0 0 .4-6.37 4.6 4.6 0 0 0-8.8-1A3.7 3.7 0 0 0 9.8 20z"/></symbol>
<symbol id="i-rain" viewBox="0 0 24 24"><path d="M7.2 15.5h9.6a3.7 3.7 0 0 0 .5-7.37 5.3 5.3 0 0 0-10.2-1.1A4.3 4.3 0 0 0 7.2 15.5z"/><path d="M8.6 18.2l-1 2.8M12.6 18.2l-1 2.8M16.6 18.2l-1 2.8"/></symbol>
<symbol id="i-cloudrain" viewBox="0 0 24 24"><path d="M7.2 15.5h9.6a3.7 3.7 0 0 0 .5-7.37 5.3 5.3 0 0 0-10.2-1.1A4.3 4.3 0 0 0 7.2 15.5z"/><path d="M10 18.2l-1 2.8M15 18.2l-1 2.8"/></symbol>
<symbol id="i-snow" viewBox="0 0 24 24"><path d="M7.2 15.5h9.6a3.7 3.7 0 0 0 .5-7.37 5.3 5.3 0 0 0-10.2-1.1A4.3 4.3 0 0 0 7.2 15.5z"/><path d="M8 19.6h.01M12 19.6h.01M16 19.6h.01M10 21.6h.01M14 21.6h.01" stroke-width="2.4"/></symbol>
<symbol id="i-cloudsnow" viewBox="0 0 24 24"><path d="M7.2 15.5h9.6a3.7 3.7 0 0 0 .5-7.37 5.3 5.3 0 0 0-10.2-1.1A4.3 4.3 0 0 0 7.2 15.5z"/><path d="M9.5 19.8h.01M14.5 19.8h.01" stroke-width="2.4"/></symbol>
<symbol id="i-sunrain" viewBox="0 0 24 24"><path d="M4.6 9.4a3.7 3.7 0 1 1 6.9-2.3M8 1.4v1.6M2.2 7h1.7M3.9 2.9l1.2 1.2M12.1 2.9l-1.2 1.2"/><path d="M9.8 17.5h8a3.2 3.2 0 0 0 .4-6.37 4.6 4.6 0 0 0-8.8-1A3.7 3.7 0 0 0 9.8 17.5z"/><path d="M11.4 19.8l-.8 2.2M15.6 19.8l-.8 2.2"/></symbol>
<symbol id="i-sunsnow" viewBox="0 0 24 24"><path d="M4.6 9.4a3.7 3.7 0 1 1 6.9-2.3M8 1.4v1.6M2.2 7h1.7M3.9 2.9l1.2 1.2M12.1 2.9l-1.2 1.2"/><path d="M9.8 17.5h8a3.2 3.2 0 0 0 .4-6.37 4.6 4.6 0 0 0-8.8-1A3.7 3.7 0 0 0 9.8 17.5z"/><path d="M11 20.8h.01M15.4 20.8h.01" stroke-width="2.4"/></symbol>
</defs></svg>'''


def header():
    return '''<a class="skip" href="#main">本文へ移動</a>
<header class="top">
  <a class="logo" href="/">HIROSHIMA NOH BREWERY</a>
  <nav class="nav" aria-label="メニュー">
    <a href="/#beers">ビール</a><a href="/#finder">選び方</a><a href="/#gift">ギフト</a><a href="/#limited">限定</a><a href="/#story">畑と醸造所</a><a href="/#business">お店・法人の方へ</a><a href="/beer-forecast/" aria-current="page">予報</a>
  </nav>
  <a class="shop" href="https://nohbrewery.base.shop/" data-cta="bf-header"><span class="lg">オンライン</span>ショップ</a>
  <details class="menu">
    <summary aria-label="メニュー"></summary>
    <nav aria-label="メニュー（スマートフォン）">
      <a href="/beer-forecast/">クラフトビール予報</a><a href="/#beers">定番の六本</a><a href="/#finder">三つの問いで選ぶ</a><a href="/#gift">ギフト・セット</a>
      <a href="/#limited">限定醸造</a><a href="/#story">畑と醸造所</a><a href="/#business">お店・法人の方へ</a><a href="/#faq">よくある質問</a>
      <a href="https://nohbrewery.base.shop/" data-cta="bf-menu">オンラインショップ</a>
    </nav>
  </details>
</header>'''


def footer():
    return f'''<footer>
  <div class="wrap">
    <svg class="wordmark" viewBox="0 0 1000 74" aria-hidden="true"><text x="0" y="66" textLength="1000" lengthAdjust="spacingAndGlyphs">HIROSHIMA NOH BREWERY</text></svg>
    <div class="foot">
      <div>
        <p>広島の農が醸すクラフトビール</p>
        <p>株式会社なちゅbio / HIROSHIMA NOH BREWERY</p>
        <p><a href="mailto:mail@nachubio.com" data-cta="bf-footer-mail">mail@nachubio.com</a> / <a href="tel:09038899469" data-cta="bf-footer-tel">090-3889-9469</a></p>
        <p>広島県三次市吉舎町海田原917-1</p>
      </div>
      <div>
        <p class="fh">つながる</p>
        <p class="frow"><a href="https://page.line.me/518ubham" target="_blank" rel="noopener">LINE</a><a href="https://www.instagram.com/hiroshimanohbrewery/" target="_blank" rel="noopener">Instagram</a><a href="https://twitter.com/NohBrewery" target="_blank" rel="noopener">X</a><a href="https://www.facebook.com/hiroshimanohbrewery" target="_blank" rel="noopener">Facebook</a><a href="https://www.youtube.com/@hiroshimanohbrewery8975" target="_blank" rel="noopener">YouTube</a></p>
      </div>
      <nav class="fnav" aria-label="サイトの案内">
        <div><p class="fh">買う・飲む</p><ul>
          <li><a href="https://nohbrewery.base.shop/" data-cta="bf-footer">オンラインショップ（BASE）</a></li>
          <li><a href="{SITE}/products/">ビールの一覧</a></li>
          <li><a href="{SITE}/eatbuy/">飲める・買えるお店</a></li>
          <li><a href="{KOCCHAN_URL}">直営店 こっちゃん所</a></li></ul></div>
        <div><p class="fh">知る</p><ul>
          <li><a href="/">トップページ</a></li>
          <li><a href="/beer-forecast/">クラフトビール予報</a></li>
          <li><a href="{SITE}/news/">お知らせ・受賞</a></li>
          <li><a href="{SITE}/beer-game/">遊べる「ビール工房」</a></li></ul></div>
        <div><p class="fh">お店・法人の方</p><ul>
          <li><a href="{SITE}/bis/" data-cta="bf-footer-bis">業務用の仕入れ</a></li>
          <li><a href="{OEM_URL}" data-cta="bf-footer-oem">オリジナルビールの製造</a></li>
          <li><a href="https://goooods.com/@noh" data-cta="bf-footer-goooods">卸（goooods）</a></li></ul></div>
        <div><p class="fh">読む・相談する</p><ul>
          <li><a href="{BLOG_URL}">飲食店向けのブログ</a></li>
          <li><a href="{SITE}/contact/" data-cta="bf-footer-form">ご注文・お問い合わせ</a></li>
          <li><a href="#main">ページの先頭へ</a></li></ul></div>
      </nav>
      <div class="legal">
        <p>20歳未満の飲酒は法律で禁止されています。飲酒運転は法律で禁止されています。妊娠中・授乳期の飲酒は、胎児・乳児の発育に悪影響を与えるおそれがあります。お酒は適量を。</p>
        <p>クラフトビール指数は、公的な統計と気象データから計算した目安で、実際の販売数量を約束するものではありません。</p>
        <p class="ga">このサイトでは、利用状況を知るために Google アナリティクスを使っています。Cookie を使って、個人を特定しない形でデータを集めています。<a href="https://policies.google.com/technologies/partner-sites?hl=ja" target="_blank" rel="noopener">Google によるデータの使い方</a> ／ <a href="https://tools.google.com/dlpage/gaoptout?hl=ja" target="_blank" rel="noopener">計測を止める方法</a></p>
        <p>&copy; HIROSHIMA NOH BREWERY / 株式会社なちゅbio<span class="upd">最終更新 <!--d:upd--><time datetime="{UPDATED}">{UPDATED_JA}</time><!--/d:upd--></span></p>
      </div>
    </div>
  </div>
</footer>'''


# ---------------------------------------------------------------- SVG のグラフ
def chart_dow(beer, out):
    """曜日ごとの指数：2系列の棒（家で／お店で）。値は棒の上に。"""
    W, H, L, R, T, B = 560, 300, 34, 8, 26, 30
    mx = 200
    pw = (W - L - R) / 7
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="曜日ごとの指数。家で飲む（ビールの購入）は月曜{round(beer[0])}、金曜{round(beer[4])}、土曜{round(beer[5])}、日曜{round(beer[6])}。お店で飲む（飲酒代）は月曜{round(out[0])}、金曜{round(out[4])}、土曜{round(out[5])}、日曜{round(out[6])}。">']
    for g in (0, 50, 100, 150, 200):
        y = H - B - (H - T - B) * g / mx
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}"/><text x="{L-6}" y="{y+4:.1f}" text-anchor="end">{g}</text>')
    for i in range(7):
        x0 = L + pw * i + pw / 2
        for j, (v, cls) in enumerate(((beer[i], 'b1'), (out[i], 'b2'))):
            h = (H - T - B) * v / mx
            x = x0 - 20 + j * 22
            y = H - B - h
            s.append(f'<path class="{cls}" d="M{x:.1f} {H-B}V{y+3:.1f}q0-3 3-3h12q3 0 3 3V{H-B}z"><title>{WD[i]}曜 {"家で飲む" if j==0 else "お店で飲む"} {round(v)}</title></path>')
            if i >= 4 or i == 0:
                s.append(f'<text class="v" x="{x+9:.1f}" y="{y-5:.1f}" text-anchor="middle">{round(v)}</text>')
        s.append(f'<text x="{x0:.1f}" y="{H-9}" text-anchor="middle">{WD[i]}</text>')
    s.append('</svg>')
    return ''.join(s)


def chart_month(beer, out):
    """月ごとの指数：2本の線。端に名前、山に値。"""
    W, H, L, R, T, B = 560, 300, 34, 76, 24, 30
    lo, hi = 50, 160
    def X(i): return L + (W - L - R) * i / 11
    def Y(v): return H - B - (H - T - B) * (v - lo) / (hi - lo)
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="月ごとの平均の指数。家で飲むは1月{round(beer[0])}から8月{round(beer[7])}へ上がり、12月が{round(beer[11])}でいちばん高い。お店で飲むは年間をとおして90〜105で、12月だけ{round(out[11])}に上がる。">']
    for g in (50, 75, 100, 125, 150):
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}"/><text x="{L-6}" y="{Y(g)+4:.1f}" text-anchor="end">{g}</text>')
    for i in range(12):
        s.append(f'<text x="{X(i):.1f}" y="{H-9}" text-anchor="middle">{i+1}{"月" if i in (0,11) else ""}</text>')
    for vals, ln, dc, name in ((out, 'ln2', 'd2', 'お店で飲む'), (beer, 'ln1', 'd1', '家で飲む')):
        s.append(f'<path class="{ln}" d="M' + 'L'.join(f'{X(i):.1f} {Y(v):.1f}' for i, v in enumerate(vals)) + '"/>')
        for i, v in enumerate(vals):
            s.append(f'<circle class="{dc}" cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4"><title>{i+1}月 {name} {round(v)}</title></circle>')
    s.append(f'<text class="v" x="{X(7):.1f}" y="{Y(beer[7])-10:.1f}" text-anchor="middle">{round(beer[7])}</text>')
    s.append(f'<text class="v" x="{X(0):.1f}" y="{Y(beer[0])+18:.1f}" text-anchor="middle">{round(beer[0])}</text>')
    s.append(f'<text class="v" x="{X(11)+10:.1f}" y="{Y(beer[11])-6:.1f}">家で {round(beer[11])}</text>')
    s.append(f'<text class="v" x="{X(11)+10:.1f}" y="{Y(out[11])+16:.1f}">お店で {round(out[11])}</text>')
    s.append('</svg>')
    return ''.join(s)


def chart_temp(pT, pT26, knot=26):
    """最高気温とビール購入の関係（20℃の日を100とした比）。"""
    W, H, L, R, T, B = 560, 300, 40, 16, 24, 40
    t0, t1 = 0, 38
    def f(t): return pT / 100 * t + (pT26 - pT) / 100 * max(0, t - knot)
    def val(t): return 100 * math.exp(f(t) - f(20))
    lo, hi = 80, 130
    def X(t): return L + (W - L - R) * (t - t0) / (t1 - t0)
    def Y(v): return H - B - (H - T - B) * (v - lo) / (hi - lo)
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="最高気温とビールの購入の関係。20℃の日を100とすると、0℃で{round(val(0))}、26℃で{round(val(26))}、30℃で{round(val(30))}、35℃で{round(val(35))}。26℃を超えると伸びが大きくなる。">']
    for g in (80, 90, 100, 110, 120, 130):
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}"/><text x="{L-6}" y="{Y(g)+4:.1f}" text-anchor="end">{g}</text>')
    for t in (0, 5, 10, 15, 20, 25, 30, 35):
        s.append(f'<text x="{X(t):.1f}" y="{H-B+18}" text-anchor="middle">{t}</text>')
    s.append(f'<text x="{W-R}" y="{H-4}" text-anchor="end">その日の最高気温（℃）</text>')
    s.append(f'<line class="ref" x1="{X(knot):.1f}" x2="{X(knot):.1f}" y1="{T}" y2="{H-B}"/><text x="{X(knot)+6:.1f}" y="{H-B-8}">26℃</text>')
    pts = [(t, val(t)) for t in (0, knot, 38)]
    s.append('<path class="ln1" d="M' + 'L'.join(f'{X(t):.1f} {Y(v):.1f}' for t, v in pts) + '"/>')
    for t in (10, 20, 30, 35):
        s.append(f'<circle class="d1" cx="{X(t):.1f}" cy="{Y(val(t)):.1f}" r="4"><title>{t}℃ {round(val(t))}</title></circle>')
        s.append(f'<text class="v" x="{X(t):.1f}" y="{Y(val(t))-10:.1f}" text-anchor="middle">{round(val(t))}</text>')
    s.append(f'<text x="{X(13):.1f}" y="{Y(val(13))+28:.1f}" text-anchor="middle">26℃まで：1℃で +{pT:.1f}%</text>')
    s.append(f'<text x="{X(27.4):.1f}" y="{Y(98.5):.1f}">26℃から：1℃で +{pT26:.1f}%</text>')
    s.append('</svg>')
    return ''.join(s)


def chart_pref_month(idx, tmax):
    """県ごとの月別：指数の棒（5段階の色）と、平年の最高気温（数字）。"""
    W, H, L, R, T, B = 560, 290, 34, 8, 24, 48
    mx = 160
    pw = (W - L - R) / 12
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="月ごとの指数（平年）。' + '、'.join(f'{i+1}月{round(v)}' for i, v in enumerate(idx)) + '。">']
    for g in (0, 50, 100, 150):
        y = H - B - (H - T - B) * g / mx
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}"/><text x="{L-6}" y="{y+4:.1f}" text-anchor="end">{g}</text>')
    for i, v in enumerate(idx):
        x = L + pw * i + pw / 2 - 11
        h = (H - T - B) * v / mx
        y = H - B - h
        s.append(f'<path style="fill:var(--l{level(v)})" d="M{x:.1f} {H-B}V{y+3:.1f}q0-3 3-3h16q3 0 3 3V{H-B}z"><title>{i+1}月 指数 {round(v)}</title></path>')
        s.append(f'<text class="v" x="{x+11:.1f}" y="{y-6:.1f}" text-anchor="middle">{round(v)}</text>')
        s.append(f'<text x="{x+11:.1f}" y="{H-B+16}" text-anchor="middle">{i+1}月</text>')
        s.append(f'<text x="{x+11:.1f}" y="{H-B+34}" text-anchor="middle">{n1(tmax[i])}</text>')
    s.append(f'<text x="{L-6}" y="{H-B+34}" text-anchor="end">℃</text>')
    s.append('</svg>')
    return ''.join(s)


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'
