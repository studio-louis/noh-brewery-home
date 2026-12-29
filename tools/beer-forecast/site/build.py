"""クラフトビール予報のページ一式をつくる。
入力：params.json（計算の係数と平年値）、facts.json（文章に使う数字）、src/（JS・CSS）
出力：OUT/beer-forecast/ 以下の HTML・JS・CSS・データ
"""
import sys, os, json, hashlib, shutil, datetime, math, csv, io
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_common import *

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'dist')
BF = os.path.join(OUT, 'beer-forecast')
P = json.load(open(os.path.join(HERE, 'params.json'), encoding='utf-8'))
F = json.load(open(os.path.join(HERE, 'facts.json'), encoding='utf-8'))
PREFS = P['prefs']
BY = {p['slug']: p for p in PREFS}
REGIONS = ['北海道・東北', '関東', '中部', '近畿', '中国', '四国', '九州・沖縄']
M = F['model']
NAT = F['nat2027']
TODAY_CSV, TODAY_JSON = 'craft-beer-index-today.csv', 'craft-beer-index-today.json'      # 中身は、毎朝の書き出し（daily.js）が作る
TILE = {'hokkaido': (13, 0), 'aomori': (13, 1), 'akita': (12, 2), 'iwate': (13, 2), 'yamagata': (12, 3), 'miyagi': (13, 3),
        'ishikawa': (8, 4), 'toyama': (9, 4), 'niigata': (10, 4), 'fukushima': (12, 4),
        'fukui': (8, 5), 'gifu': (9, 5), 'nagano': (10, 5), 'gunma': (11, 5), 'tochigi': (12, 5), 'ibaraki': (13, 5),
        'shimane': (4, 6), 'tottori': (5, 6), 'hyogo': (6, 6), 'kyoto': (7, 6), 'shiga': (8, 6), 'yamanashi': (10, 6), 'saitama': (11, 6), 'tokyo': (12, 6), 'chiba': (13, 6),
        'saga': (0, 7), 'fukuoka': (1, 7), 'oita': (2, 7), 'yamaguchi': (3, 7), 'hiroshima': (4, 7), 'okayama': (5, 7), 'osaka': (7, 7), 'nara': (8, 7), 'mie': (9, 7), 'aichi': (10, 7), 'shizuoka': (11, 7), 'kanagawa': (12, 7),
        'nagasaki': (0, 8), 'kumamoto': (1, 8), 'miyazaki': (2, 8), 'ehime': (4, 8), 'kagawa': (5, 8), 'wakayama': (7, 8),
        'kagoshima': (1, 9), 'kochi': (4, 9), 'tokushima': (5, 9), 'okinawa': (0, 10)}
assert len(TILE) == 47 and len(set(TILE.values())) == 47


def short(p):
    return p['name'] if p['name'] == '北海道' else p['name'][:-1]


def full(sh):
    for p in PREFS:
        if short(p) == sh:
            return p['name']
    return sh


def write(path, text, binary=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb' if binary else 'w', **({} if binary else {'encoding': 'utf-8', 'newline': '\n'})) as f:
        f.write(text)


def hashed(name, data):
    h = hashlib.sha256(data if isinstance(data, bytes) else data.encode('utf-8')).hexdigest()[:8]
    a, b = name.rsplit('.', 1)
    return f'{a}-{h}.{b}'


# ------------------------------------------------------------ 共通の HTML 片
def head(title, desc, url, og_img, og_alt, ld, css, preload_font):
    return f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="HIROSHIMA NOH BREWERY">
<meta property="og:locale" content="ja_JP">
<meta property="og:title" content="{esc(title.split('｜HIROSHIMA')[0])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F4EC" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#121813" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/noh-home/1/img/icon.png" type="image/png" sizes="96x96">
<link rel="apple-touch-icon" href="/noh-home/1/img/icon-180.png">
<link rel="preload" href="/beer-forecast/font/{preload_font}" as="font" type="font/woff2" crossorigin>
<link rel="preconnect" href="https://www.jma.go.jp" crossorigin>
{ld}
<link rel="stylesheet" href="/beer-forecast/{css}">
</head>'''


def pref_select(cur=None):
    o = ['<select id="bf-pref" name="pref" autocomplete="off">']
    for r in REGIONS:
        o.append(f'<optgroup label="{r}">')
        for p in PREFS:
            if p['region'] == r:
                o.append(f'<option value="{p["slug"]}"{" selected" if p["slug"] == cur else ""}>{p["name"]}</option>')
        o.append('</optgroup>')
    o.append('</select>')
    return ''.join(o)


# <!--d:名前-->〜<!--/d:名前--> は、毎朝の書き出し（daily.js）が、その日の数字に置きかえるところ
def slot(key, default=''):
    return f'<!--d:{key}-->{default}<!--/d:{key}-->'


def card_block():
    return f'''<article class="leaf" id="bf-card" aria-live="polite" aria-labelledby="bf-date">
        <header class="leaf-head"><span id="bf-date">{slot('date', 'きょう')}</span><span id="bf-place">{slot('place')}</span></header>
        <div class="leaf-body">
          <div class="modes" id="bf-modes" role="group" aria-label="指数の種類"><button type="button" data-mode="beer" aria-pressed="true">家で飲む</button><button type="button" data-mode="out" aria-pressed="false">お店で飲む</button></div>
          <p class="idx"><span class="idx-l">クラフトビール指数</span><strong id="bf-idx">{slot('idx', '—')}</strong>{slot('level', '<span id="bf-level" class="lv"></span>')}</p>
          <p class="say" id="bf-say">{slot('say', 'その県の平年の平均的な日を100とした目安です。')}</p>
          <div class="wx" id="bf-wx">{slot('wx')}</div>
          <dl class="parts" id="bf-parts" aria-label="指数の内訳（ふだんの日とくらべた増減）">{slot('parts')}</dl>
          <p class="status" id="bf-status">{slot('status', '計算のデータを読み込んでいます…')}</p>
          <noscript><p>毎朝計算した数字を表示しています。JavaScript を有効にすると、最新の予報での計算、12か月の暦、全国の地図、保存とシェアが使えます。</p></noscript>
          <div class="acts"><button type="button" class="btn pri" id="bf-save-img">画像で保存</button><button type="button" class="btn" id="bf-share">シェアする</button></div>
          <p class="sh"><a id="bf-sh-x" href="https://twitter.com/intent/tweet?url=https%3A%2F%2Fhiroshima-noh-brewery.com%2Fbeer-forecast%2F" target="_blank" rel="noopener">X</a><a id="bf-sh-line" href="https://social-plugins.line.me/lineit/share?url=https%3A%2F%2Fhiroshima-noh-brewery.com%2Fbeer-forecast%2F" target="_blank" rel="noopener">LINE</a><a id="bf-sh-fb" href="https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fhiroshima-noh-brewery.com%2Fbeer-forecast%2F" target="_blank" rel="noopener">Facebook</a><button type="button" id="bf-copy">文とリンクをコピー</button></p>
          <div class="reco" id="bf-reco"></div>
          <p class="age">おすすめは醸造所からの提案で、指数の計算とは別です。お酒は20歳になってから、適量を。</p>
        </div>
      </article>'''


def week_block(extra_note=''):
    return f'''<section class="sec" id="week" aria-labelledby="h-week"><div class="wrap">
    <h2 id="h-week">これからの1週間</h2>
    <p class="lead" id="bf-sum">{slot('sum')}</p>
    <ol class="week-list" id="bf-week">{slot('week')}</ol>
    <p class="note">日にちを押すと、上のカードがその日に切りかわります。きょう・あすは気象庁の府県天気予報、あさって以降は週間天気予報の最高気温と降水確率で計算します。予報のない日は平年値（1991〜2020年）を使います。{extra_note}</p>
    <div class="calc noprint">
      <div><h3>お店の方へ：ふだんの本数から、目安を出す</h3>
      <label>ふだんの1日に出る本数（杯数）<input id="bf-calc-n" type="number" inputmode="numeric" min="1" max="99999" step="1" placeholder="例：24" autocomplete="off"></label>
      <p class="note">入れた数に「指数÷100」を掛けただけの目安です。数字は、お使いの端末の中だけに保存します。</p></div>
      <ol id="bf-calc-out" aria-live="polite"></ol>
    </div>
  </div></section>'''


def trade_block():
    """クラフトビールを扱う事業者（飲食店・酒販店・醸造所）への言葉と、使い方"""
    h, o = M['beer'], M['out']
    return f'''<section class="sec" id="trade" aria-labelledby="h-trade"><div class="wrap">
    <h2 id="h-trade"><span class="ib">クラフトビールを扱う、</span><span class="ib">全国のみなさんへ</span></h2>
    <p class="lead">仕入れが多すぎると、おいしい時期を過ぎてしまう。少なすぎると、飲みたい人に届かない。その量を決めるときの、目安のひとつになればと思い、この予報をつくりました。無料で、登録もいりません。お店の中での共有や印刷も、どうぞご自由に。</p>
    <p class="sign"><span class="ib">広島県三次市の醸造所</span><span class="ib">HIROSHIMA NOH BREWERY</span></p>
    <ul class="uses">
      <li><h3>飲食店・ビアバー</h3><p>「お店で飲む」指数を見てください。金曜は月曜の{o['dow'][4]:.1f}倍、土曜は{o['dow'][5]:.1f}倍。月〜木曜でも、祝日の前の日はふだんの同じ曜日の{o['prehol']:.1f}倍。3連休の日曜は、ふだんの日曜の{o['ren']:.1f}倍。樽の用意と、人の配置の目安に。</p><button type="button" class="btn" data-go="out">「お店で飲む」指数を見る</button></li>
      <li><h3>酒販店・小売店</h3><p>「家で飲む」指数を見てください。土曜は月曜の{h['dow'][5]:.1f}倍。3連休は、金・土・日ともふだんの{h['ren']:.1f}倍。最高気温が26℃をこえると、1℃ごとに約{h['pT26']:.1f}%増えます。週末と連休の前の、仕入れの目安に。</p><button type="button" class="btn" data-go="beer">「家で飲む」指数を見る</button></li>
      <li><h3>醸造所</h3><p>12か月の暦を見てください。山は年末とお盆、谷は1月と2月。仕込みと発送の日を、逆算する目安に。</p><a class="btn" href="#year">12か月の暦を見る</a></li>
    </ul>
    <p class="note">どれも、国の統計から計算した全体の目安です。お店の場所や、近くの催しは入っていません。ご自分のお店の記録とくらべながらお使いください。ほしい数字やご意見は、<a href="mailto:mail@nachubio.com">mail@nachubio.com</a> へお寄せください。</p>
  </div></section>'''


def cal_block():
    leg = ''.join(f'<li><i class="l{i}"></i>{LV[i]}（{LV_RANGE[i]}）</li>' for i in range(1, 6))
    return f'''<section class="sec band" id="year" aria-labelledby="h-year"><div class="wrap">
    <h2 id="h-year">12か月の暦</h2>
    <p class="lead">今月から12か月分の指数を、平年の気温と雨で計算しました。色が濃い日ほど、よく出ます。日にちを押すと、数字が出ます。</p>
    <ul class="legend">{leg}<li><i class="dot"></i>この12か月でとくに出る12日</li></ul>
    <div class="cal needs-js" id="bf-cal" tabindex="0" aria-label="12か月の暦（横にスクロールできます）"></div>
    <p class="cal-detail" id="bf-cal-detail" aria-live="polite">日にちを選ぶと、ここに指数が出ます。</p>
    <div class="two">
      <div><h3>この12か月で、とくに出る10日</h3><ol class="toplist" id="bf-top"></ol></div>
      <div class="savebox noprint"><h3>保存して、手もとで使う</h3>
        <p><span data-pname>選んだ県</span>の1年分（366日）の指数を、表計算ソフトで開ける形で保存できます。とくに出る12日は、カレンダーのアプリに入れられます。</p>
        <div class="acts"><button type="button" class="btn" id="bf-csv">1年分を CSV で保存</button><button type="button" class="btn" id="bf-ics">とくに出る日をカレンダーへ</button><button type="button" class="btn" id="bf-print">印刷・PDF</button></div>
        <p class="note">選んだ都道府県と「家で飲む／お店で飲む」の切り替えは、この端末がおぼえます。次に開いたときも同じ県から始まります。「現在地から選ぶ」の位置は、いちばん近い県をえらぶためだけに使い、どこにも送りません。</p>
      </div>
    </div>
  </div></section>'''


def cta_block(local=False):
    extra = f'<a class="btn" href="{SITE}/eatbuy/" data-cta="bf-cta-eatbuy">広島で飲める・買えるお店</a>' if local else ''
    return f'''<section class="cta" aria-labelledby="h-cta"><div class="wrap">
    <h2 id="h-cta">広島の畑から、食卓の一杯へ。</h2>
    <p>このページをつくっているのは、広島県三次市の小さな醸造所です。八朔、ピオーネ、ヤーコン茶、もち麦。広島の農産物でつくる定番の6銘柄を、全国へお届けしています。</p>
    <div class="acts"><a class="btn pri" href="https://nohbrewery.base.shop/" data-cta="bf-cta-shop">オンラインショップで見る</a><a class="btn" href="{SITE}/bis/" data-cta="bf-cta-bis">お店の方へ：業務用の仕入れ</a>{extra}</div>
    <p class="age">20歳未満の飲酒は法律で禁止されています。</p>
  </div></section>'''


def all_prefs_block(cur=None):
    o = []
    for r in REGIONS:
        o.append(f'<p class="plist-h">{r}</p><ul class="plist">')
        for p in PREFS:
            if p['region'] == r:
                ac = ' aria-current="page"' if p['slug'] == cur else ''
                o.append(f'<li><a href="/beer-forecast/{p["slug"]}/"{ac}>{p["name"]}</a></li>')
        o.append('</ul>')
    return ''.join(o)


def scripts(js, params):
    return f'''<div id="bf-toast" role="status" hidden></div>
{ICONS}
<script src="/beer-forecast/{js}" defer></script>'''


# ------------------------------------------------------------ 中身のかたまり（全国ページ）
def findings():
    b, o, h = M['beer'], M['out'], M['holdout']['beer']['true']
    nb, no = NAT['beer'], NAT['out']
    dom = b['dom']
    top = ''.join(f'<li><button type="button" tabindex="-1" style="cursor:default"><span>{int(d[5:7])}月{int(d[8:10])}日（{w}）</span><small></small><b>{round(v)}</b></button></li>' for d, w, v in nb['top'])
    hot = (math.exp(5 * b['pT26'] / 100) - 1) * 100
    cool = (1 - math.exp(-5 * b['pT'] / 100)) * 100
    return f'''<section class="sec" id="findings" aria-labelledby="h-find"><div class="wrap">
    <h2 id="h-find">2,861日分のデータで、わかったこと</h2>
    <p class="lead">総務省「家計調査」の日ごとの支出（2019年1月〜2026年10月）と、気象庁の毎日の気温・雨を突き合わせました。数字はすべて、この分析の結果です。</p>
    <ul class="legend"><li><i class="s1"></i>家で飲む（ビールの購入）</li><li><i class="s2"></i>お店で飲む（外食の飲酒代）</li></ul>
    <div class="finds">
      <article class="find"><div><h3>いちばん効くのは、天気より曜日</h3>
        <p>家で飲むビールの購入は、土曜が月曜の{b['dow'][5]:.1f}倍、日曜が{b['dow'][6]:.1f}倍。お店で飲むお酒は、金曜が月曜の{o['dow'][4]:.1f}倍、土曜が{o['dow'][5]:.1f}倍です。</p>
        <p>平日の祝日は、家で{b['hol']:.1f}倍。祝日の前の日は、お店で{o['prehol']:.1f}倍になります（月〜木曜の場合）。</p>
        <p>3連休（月曜が祝日）は、お店で飲むお酒が、日曜にふだんの日曜の{o['ren']:.1f}倍。家で飲むビールは、金・土・日ともふだんの{b['ren']:.1f}倍でした。</p></div>
        <div class="fig">{chart_dow(nb['dow'], no['dow'])}<p class="note">曜日ごとの平均の指数（2027年の暦、全国、平年の天気）。</p></div></article>
      <article class="find"><div><h3>26℃をこえると、気温の効き方が2倍以上に</h3>
        <p>最高気温が1℃高いと、ビールの購入は26℃までは+{b['pT']:.1f}%、26℃をこえると+{b['pT26']:.1f}%。同じ日付なら、30℃の日と35℃の日で約{hot:.0f}%の差がつきます。</p>
        <p>この期間のデータでは、猛暑で伸びが止まる様子は見られませんでした。境目は、25〜30℃のどこに置いても、あてはまりはほぼ同じです（差がいちばんはっきり出たのが26℃）。</p>
        <p>気象庁の調査（2017年公表）は、東京のスーパーでビールの販売数が急に増える目安を、1日の平均気温で26℃としています。最高気温にすると、およそ30℃です。</p></div>
        <div class="fig">{chart_temp(b['pT'], b['pT26'])}<p class="note">最高気温20℃の日を100としたときの、ビールの購入の目安（曜日や季節の影響をのぞいた、気温だけの効果）。</p></div></article>
      <article class="find"><div><h3>雨の日は、{abs(b['rain']):.0f}%少なくなる</h3>
        <p>1ミリ以上の雨が降った日は、降らない日より約{abs(b['rain']):.0f}%少なめでした。気温と雨を合わせても、天気で動くのは1〜2割ほど。曜日や行事のほうが、ずっと大きく効きます。</p></div>
        <div class="fig"><div class="tiles"><div><b>−{abs(b['rain']):.0f}%</b><span>雨の日（1ミリ以上）</span></div><div><b>+{hot:.0f}%</b><span>平年より5℃高い真夏の日</span></div><div><b>−{cool:.0f}%</b><span>平年より5℃低い春や秋の日</span></div></div></div></article>
      <article class="find"><div><h3>山は夏と12月。お店は12月だけが別格</h3>
        <p>家で飲むビールは1月が底（{round(nb['month'][0])}）で、8月（{round(nb['month'][7])}）と12月（{round(nb['month'][11])}）が山。お店で飲むお酒は年間ほぼ横ばいで、12月だけ{round(no['month'][11])}に上がります。</p></div>
        <div class="fig">{chart_month(nb['month'], no['month'])}<p class="note">月ごとの平均の指数（2027年の暦、全国、平年の天気）。</p></div></article>
      <article class="find"><div><h3>一年でいちばん出るのは、年の瀬の3日間</h3>
        <p>2027年の暦で計算すると、12月29日〜31日はふだんの日の{nb['top'][2][2]/100:.1f}〜{nb['top'][0][2]/100:.1f}倍。お盆の8月13日は{[x for x in nb['top'] if x[0].endswith('08-13')][0][2]/100:.1f}倍、父の日（6月20日）は{[x for x in nb['top'] if x[0].endswith('06-20')][0][2]/100:.1f}倍です。</p>
        <p>指数160以上の「とても出る日」は年に{nb['n160']}日。75未満の「静かな日」は{nb['n75']}日あります。</p></div>
        <div class="fig"><ol class="toplist">{top}</ol><p class="note">家で飲む指数の上位10日（2027年、全国、平年の天気）。</p></div></article>
      <article class="find"><div><h3>25日と月はじめは多く、月のなかばは少ない</h3>
        <p>月の中の日にちでも差が出ました。給料日にあたることが多い25日は+{dom['25']:.0f}%、1日は+{dom['1']:.0f}%。11日〜14日は{abs(dom['11']):.0f}〜{abs(dom['14']):.0f}%少なめです。</p></div>
        <div class="fig"><div class="tiles"><div><b>+{dom['25']:.0f}%</b><span>毎月25日</span></div><div><b>+{dom['1']:.0f}%</b><span>毎月1日</span></div><div><b>−{abs(dom['14']):.0f}%</b><span>毎月14日</span></div></div></div></article>
      <article class="find"><div><h3>お店で飲む量は、天気では動かなかった</h3>
        <p>外食の飲酒代は、気温とも雨とも、はっきりした関係が出ませんでした。前もって約束して出かける日が多いためと考えられます。そこで「お店で飲む」指数は、曜日・行事・季節だけで計算しています。</p></div>
        <div class="fig"><div class="tiles"><div><b>{o['dow'][4]:.1f}倍</b><span>金曜（月曜とくらべて）</span></div><div><b>{o['dow'][5]:.1f}倍</b><span>土曜（月曜とくらべて）</span></div><div><b>{o['prehol']:.1f}倍</b><span>祝日の前の日（月〜木曜）</span></div></div></div></article>
    </div>
  </div></section>'''


def month_table():
    rows = []
    for p in PREFS:
        f = F['pref'][p['slug']]
        tds = ''.join(f'<td class="k l{level(v)}">{round(v)}</td>' for v in f['month'])
        rows.append(f'<tr><th scope="row"><a href="/beer-forecast/{p["slug"]}/">{p["name"]}</a></th>{tds}<td>{n1(f["d30"])}</td></tr>')
    ths = ''.join(f'<th scope="col">{m}月</th>' for m in range(1, 13))
    return f'''<section class="sec band" id="monthly" aria-labelledby="h-monthly"><div class="wrap">
    <h2 id="h-monthly">47都道府県・月ごとの指数（平年）</h2>
    <p class="lead">平年の気温と雨で計算した、月ごとの平均です。どの県も、その県の年平均を100にそろえています。県名を押すと、その県のくわしいページへ。</p>
    <div class="tbl tall" tabindex="0" role="region" aria-label="47都道府県・月ごとのクラフトビール指数（縦と横にスクロールできます）"><table class="data">
      <caption>クラフトビール指数（家で飲む）の月平均。2025〜2028年の暦で平均。右端は真夏日（最高気温30℃以上）の平年の日数。</caption>
      <thead><tr><th scope="col">都道府県</th>{ths}<th scope="col">真夏日（日/年）</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div>
    <p class="note">気温と雨は、各都道府県の県庁所在地の平年値（気象庁、1991〜2020年）。この表は <a href="/beer-forecast/data/craft-beer-index-monthly.csv" download>CSV で保存</a>できます。</p>
  </div></section>'''


def stats_table(cur=None):
    R = F['rank']
    rows = []
    for p in PREFS:
        f = F['pref'][p['slug']]
        a, q, i = f['beer_amt'], f['beer_qty'], f['insyu']
        nt = f'{f["nta_beer"]:.1f}' if f['nta_beer'] is not None else '—'
        cls = ' class="me"' if p['slug'] == cur else ''
        rows.append(f'<tr{cls}><th scope="row"><a href="/beer-forecast/{p["slug"]}/">{p["name"]}</a></th><td>{esc(f["city"])}</td><td data-v="{a[1]}">{yen(a[1])}</td><td data-v="{a[0]}">{a[0]}</td><td data-v="{q[1]}">{q[1]:.2f}</td><td data-v="{i[1]}">{yen(i[1])}</td><td data-v="{f["nta_beer"] if f["nta_beer"] is not None else -1}">{nt}</td><td data-v="{f["d30"]}">{n1(f["d30"])}</td></tr>')
    nat_a = [x for x in R['beer_amt'] if x[0] == '全国'][0][1]
    nat_q = [x for x in R['beer_qty'] if x[0] == '全国'][0][1]
    nat_i = [x for x in R['insyu'] if x[0] == '全国'][0][1]
    cols = ['県庁所在市', 'ビールの支出（円/年）', '支出の順位（52都市中）', 'ビールの購入量（L/年）', '外食の飲酒代（円/年）', '成人1人のビール消費量（L/年）', '真夏日（日/年）']
    ths = ''.join(f'<th scope="col" aria-sort="none"><button type="button">{c}</button></th>' if k else f'<th scope="col">{c}</th>' for k, c in enumerate(cols))
    return f'''<div class="tbl tall" tabindex="0" role="region" aria-label="都道府県別・ビールの統計（縦と横にスクロールできます）"><table class="data" id="bf-stats">
      <caption>見出しを押すと並べかえられます。全国平均：ビールの支出 {yen(nat_a)}円、購入量 {nat_q:.2f}L、飲酒代 {yen(nat_i)}円（家計調査）／成人1人のビール消費量 {R['nta_avg'][0]}L（国税庁、沖縄県をのぞく）。</caption>
      <thead><tr><th scope="col" aria-sort="none"><button type="button">都道府県</button></th>{ths}</tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div>'''


def stats_section():
    R = F['rank']
    amt = [x for x in R['beer_amt'] if x[0] != '全国']
    ins = [x for x in R['insyu'] if x[0] != '全国']
    nta = R['nta']
    nat_a = [x for x in R['beer_amt'] if x[0] == '全国'][0][1]
    return f'''<section class="sec" id="stats" aria-labelledby="h-stats"><div class="wrap">
    <h2 id="h-stats">都道府県別・ビールの統計</h2>
    <p class="lead">指数とは別に、ビールが実際にどれだけ買われ、飲まれているかを、国の統計から並べました。</p>
    <ul class="keys">
      <li><b>家で買うビール</b>　1世帯の年間の支出がいちばん多いのは{amt[0][0]}（{yen(amt[0][1])}円）。{amt[1][0]}（{yen(amt[1][1])}円）、{amt[2][0]}（{yen(amt[2][1])}円）がつづきます。全国平均は{yen(nat_a)}円。</li>
      <li><b>お店で飲むお酒</b>　外食の飲酒代は{ins[0][0]}（{yen(ins[0][1])}円）、{ins[1][0]}（{yen(ins[1][1])}円）、{ins[2][0]}（{yen(ins[2][1])}円）の順。</li>
      <li><b>成人1人当たりのビール消費量</b>　{full(nta[0][0])}（{nta[0][1]}L）、{full(nta[1][0])}（{nta[1][1]}L）、{full(nta[2][0])}（{nta[2][1]}L）の順。全国平均は{R['nta_avg'][0]}L。</li>
    </ul>
    {stats_table()}
    <p class="note">ビールの支出・購入量・飲酒代は、総務省統計局「家計調査（二人以上の世帯）」2023〜2025年平均の、都道府県庁所在市の値（東京都は区部）。順位は、政令指定都市5市を加えた52都市の中での順位です。市ごとの調査世帯は100前後と少ないため、順位は年によって動きます。成人1人のビール消費量は、国税庁「酒のしおり（令和8年7月）」の令和6年度の値で、沖縄県は表にありません。真夏日は気象庁の平年値（1991〜2020年）。この表は <a href="/beer-forecast/data/beer-stats-by-prefecture.csv" download>CSV で保存</a>できます。</p>
  </div></section>'''


def method_section():
    b, o, h, ho = M['beer'], M['out'], M['holdout']['beer']['true'], M['holdout']['out']['false']
    return f'''<section class="sec band" id="method" aria-labelledby="h-method"><div class="wrap">
    <h2 id="h-method">計算のしかた</h2>
    <p class="lead">「その日にどれだけ出るか」を、推測ではなく、公開されている統計から計算しています。式と係数は、すべてこのページとデータファイルに載せています。</p>
    <div class="method">
      <ol class="steps">
        <li><b>毎日の支出を集める</b>総務省「家計調査」（二人以上の世帯）の日別支出から、「ビール」と外食の「飲酒代」を取り出しました。2019年1月〜2026年10月の2,861日分。税率や価格が変わった前後の6つの期間をのぞいた、{b['n']:,}日を使っています（飲酒代は2023年1月以降の{o['n']:,}日）。</li>
        <li><b>毎日の天気を重ねる</b>気象庁の観測から、全国10都市の最高気温と降水量を、家計調査の地方別の世帯数で重みづけして、全国の値にしました。</li>
        <li><b>暦・気温・雨の効果を分ける</b>同じ年の同じ月の中で、日ごとのちがいを比べる回帰分析です。曜日、祝日、3連休、年末年始・お盆・大型連休、父の日、月の中の日にち、最高気温、雨の効果を、それぞれ取り出しました。</li>
        <li><b>季節の基準線をひく</b>1年を上旬・中旬・下旬の36に分け、暦と天気の影響をのぞいた「季節の動き」を求めました。</li>
        <li><b>都道府県の天気を入れる</b>県庁所在地の平年値（1991〜2020年）と気象庁の予報をあてはめます。最後に、その県の平年の年平均の日が100になるようにそろえます。</li>
      </ol>
      <div>
        <p class="formula"><b>指数</b> ＝ 100 × <b>季節</b>の基準線 × <b>暦</b>の効果 × <b>気温</b>の効果 × <b>雨</b>の効果 ÷ その県の年平均</p>
        <div class="tbl"><table class="data">
          <caption>おもな係数（家で飲む＝ビールの購入）。月曜・祝日でない日・雨の降らない日とくらべた倍率。</caption>
          <thead><tr><th scope="col">項目</th><th scope="col">効果</th></tr></thead>
          <tbody>
          <tr><th scope="row">金曜／土曜／日曜</th><td>{b['dow'][4]:.2f}倍／{b['dow'][5]:.2f}倍／{b['dow'][6]:.2f}倍</td></tr>
          <tr><th scope="row">平日の祝日／祝日の前の日</th><td>{b['hol']:.2f}倍／{b['prehol']:.2f}倍</td></tr>
          <tr><th scope="row">3連休の金・土・日</th><td>さらに{b['ren']:.2f}倍</td></tr>
          <tr><th scope="row">父の日（日曜）</th><td>さらに{b['fathers']:.2f}倍</td></tr>
          <tr><th scope="row">最高気温（26℃まで）</th><td>1℃につき +{b['pT']:.2f}%</td></tr>
          <tr><th scope="row">最高気温（26℃から上）</th><td>1℃につき +{b['pT26']:.2f}%</td></tr>
          <tr><th scope="row">雨（1ミリ以上）の日</th><td>{n1(b['rain'])}%</td></tr>
          </tbody></table></div>
        <p class="note">すべての係数と平年値は <a href="/beer-forecast/data/craft-beer-index-model.json">データファイル（JSON）</a>にあります。</p>
      </div>
    </div>
    <div class="two">
      <div><h3>どのくらい当たるか</h3>
        <p>2024年までのデータだけで式をつくり、2025年1月〜2026年10月の{h['n']}日を予測して、実績とくらべました。日ごとの上がり下がりの相関は{h['corr']:.2f}。誤差の中央値は{h['med']*100:.0f}%で、8割の日が±{h['p80']*100:.0f}%以内におさまりました。</p>
        <p>「お店で飲む」指数は、同じ検証で相関{ho['corr']:.2f}、誤差の中央値{ho['med']*100:.0f}%でした。家計調査は標本調査なので、日ごとの実績そのものにも、ばらつきがあります。</p></div>
      <div><h3>知っておいてほしいこと</h3>
        <ul class="keys" style="margin-top:0;border-top:0">
          <li>クラフトビールだけの日ごとの統計は公開されていないため、「ビール」全体の動きを手がかりにしています。クラフトビールの動きが、これと同じとはかぎりません。</li>
          <li>家計調査は、二人以上の世帯が買った分（贈り物をふくむ）の記録です。単身の世帯や、お店の仕入れはふくみません。</li>
          <li>気温の効き方は、全国共通の式です。土地ごとの暑さ・寒さへの慣れは入っていません。都道府県庁所在市ごとの月別データ（47市、2020年11月〜2026年10月）では、気温が1℃高い月は購入の回数が約1.2%多く、金額では差がはっきりしませんでした。</li>
          <li>祭りや花火などの地域の行事、スポーツの試合、値上げや税率の変更は入っていません。</li>
          <li>予報は気象庁の発表にもとづきます。予報が変われば、指数も変わります。</li>
        </ul></div>
    </div>
    <h3 style="margin-top:34px">データの出どころ</h3>
    <ul class="src">
      <li>総務省統計局「<a href="https://www.e-stat.go.jp/stat-search/files?toukei=00200561&amp;tstat=000000330001" target="_blank" rel="noopener">家計調査（家計収支編）二人以上の世帯 詳細結果表</a>」第6-16表（品目分類による日別支出）、第4-1表（都市階級・地方・都道府県庁所在市別）、第5-1表（世帯分布）。2019年1月〜2026年10月。</li>
      <li>総務省統計局「<a href="https://www.stat.go.jp/data/kakei/5.html" target="_blank" rel="noopener">家計調査 品目別都道府県庁所在市及び政令指定都市ランキング（2023年〜2025年平均）</a>」</li>
      <li>気象庁「<a href="https://www.data.jma.go.jp/stats/etrn/index.php" target="_blank" rel="noopener">過去の気象データ検索</a>」日ごとの値（2019〜2026年）、平年値（1991〜2020年、日別・月別）。</li>
      <li>気象庁「<a href="https://www.jma.go.jp/bosai/forecast/" target="_blank" rel="noopener">天気予報</a>」（府県天気予報・週間天気予報）、「<a href="https://www.jma.go.jp/bosai/amedas/" target="_blank" rel="noopener">アメダス</a>」。ページを開いたときの最新の発表を、気象庁のサイトから直接読みこんでいます。毎朝の一覧とデータファイルは、5時の発表から作っています。</li>
      <li>国税庁「<a href="https://www.nta.go.jp/taxes/sake/shiori-gaikyo/shiori/2026/index.htm" target="_blank" rel="noopener">酒のしおり（令和8年7月）</a>」令和6年度 成人1人当たりの酒類販売（消費）数量表（都道府県別）。</li>
      <li>気象庁「<a href="https://ds.data.jma.go.jp/risk/pos_chousa.html" target="_blank" rel="noopener">スーパーマーケット及びコンビニエンスストア分野における気候リスク評価に関する調査報告書</a>」（2017年1月公表）。</li>
    </ul>
    <p class="note">出典：気象庁ホームページ、総務省統計局、国税庁。これらの資料を HIROSHIMA NOH BREWERY が加工・計算して作成しました。指数は目安であり、実際の販売数量を約束するものではありません。数字を引用するときは「HIROSHIMA NOH BREWERY『クラフトビール予報』」と、このページのアドレスを示してください。</p>
  </div></section>'''


def faq_items_hub():
    b, o = M['beer'], M['out']
    nb = NAT['beer']
    t = nb['top']
    return [
        ('クラフトビール指数とは、何ですか？', f'その日にビールがどれだけ出るかを、数字にした目安です。それぞれの都道府県の、平年の平均的な日を100としています。たとえば指数150なら、ふだんの日の約1.5倍。曜日・祝日・季節といった暦と、最高気温・雨から計算します。'),
        ('ビールは、何℃からよく売れますか？', f'家計調査の分析では、「ここから」という1点はなく、最高気温が上がるほど増えます。ただし26℃を境に伸び方が変わり、26℃までは1℃につき+{b["pT"]:.1f}%、26℃をこえると+{b["pT26"]:.1f}%でした。気象庁の調査（2017年公表）は、東京のスーパーで販売数が急に増える目安を、1日の平均気温で26℃（最高気温ではおよそ30℃）としています。'),
        ('雨の日は、ビールが売れなくなりますか？', f'家で飲むビールの購入は、1ミリ以上の雨の日に約{abs(b["rain"]):.0f}%少なくなりました。一方、お店で飲むお酒（外食の飲酒代）は、雨でも気温でも、はっきりした差が出ませんでした。'),
        ('一年でいちばんビールが出る日は、いつですか？', f'年末です。2027年の暦では、12月31日（指数{round(t[0][2])}）、12月30日（{round(t[1][2])}）、12月29日（{round(t[2][2])}）の順で、ふだんの日の{t[2][2]/100:.1f}〜{t[0][2]/100:.1f}倍。夏はお盆の8月13日（{round([x for x in t if x[0].endswith("08-13")][0][2])}）、初夏は父の日（{round([x for x in t if x[0].endswith("06-20")][0][2])}）が高くなります。'),
        ('何曜日が、いちばん出ますか？', f'家で飲むビールは土曜で、月曜の{b["dow"][5]:.1f}倍。日曜が{b["dow"][6]:.1f}倍、金曜が{b["dow"][4]:.1f}倍です。お店で飲むお酒は土曜が月曜の{o["dow"][5]:.1f}倍、金曜が{o["dow"][4]:.1f}倍で、曜日の差がずっと大きくなります。3連休（月曜が祝日）の日曜は、お店で飲むお酒が、ふだんの日曜の{o["ren"]:.1f}倍になります。'),
        ('指数は、いつ更新されますか？', '画面の指数は、ページを開くたびに、気象庁の最新の発表（ふつう5時・11時・17時）を読みこんで計算します。47都道府県の一覧とデータファイル（CSV・JSON）は、毎朝、5時の発表をもとに作り直しています。暦と平年値の部分は固定です。計算の式は、2019年1月〜2026年10月の統計からつくっています。'),
        ('都道府県で指数がちがうのは、なぜですか？', 'それぞれの県庁所在地の気温と雨で計算しているからです。どの県も、その県の平年の年平均を100にそろえています。そのため県どうしの数字の差は、消費量の多い少ないではなく、「その日の天気と気候が、その県のふだんとくらべてどうか」を表します。'),
        ('クラフトビールだけのデータで、計算していますか？', 'いいえ。クラフトビールだけの日ごとの統計は公開されていないため、総務省「家計調査」の「ビール」の支出と、外食の「飲酒代」を使っています。クラフトビールの動きが、これと同じとはかぎりません。'),
        ('お店の仕入れや仕込みに、使えますか？', '目安として使えます。「ふだんの1日の本数 × 指数 ÷ 100」が、その日の見込みです。ただし、地域の行事やお店ごとの事情は入っていません。ご自分のお店の実績とくらべながら、参考のひとつにしてください。'),
        ('このページの数字を、引用してもいいですか？', 'はい。「HIROSHIMA NOH BREWERY『クラフトビール予報』」と、このページのアドレスを出典として示してください。もとの統計は、総務省統計局・気象庁・国税庁のものです。'),
    ]


def faq_block(items, hid='h-faq'):
    d = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in items)
    return f'''<section class="sec" id="faq" aria-labelledby="{hid}"><div class="wrap">
    <h2 id="{hid}">よくある質問</h2>
    <div class="faq">{d}</div>
  </div></section>'''


def faq_ld(items, url):
    return {'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}


def sorter_js():
    return '''<script>(function(){var t=document.getElementById('bf-stats');if(!t)return;var hs=t.tHead.rows[0].cells,tb=t.tBodies[0];
[].forEach.call(tb.rows,function(r,k){r.dataset.o=k});
[].forEach.call(hs,function(th,i){var b=th.querySelector('button');if(!b)return;b.addEventListener('click',function(){
var cur=th.getAttribute('aria-sort'),asc=cur==='none'?(i===0||i===3):cur!=='ascending';
[].forEach.call(hs,function(x){if(x.hasAttribute('aria-sort'))x.setAttribute('aria-sort','none')});th.setAttribute('aria-sort',asc?'ascending':'descending');
var rows=[].slice.call(tb.rows);
rows.sort(function(a,c){var x=i===0?+a.dataset.o:parseFloat(a.cells[i].dataset.v),y=i===0?+c.dataset.o:parseFloat(c.cells[i].dataset.v);
if(i!==0){if(x<0)return 1;if(y<0)return -1}return asc?x-y:y-x});rows.forEach(function(r){tb.appendChild(r)})})})})();</script>'''


# ------------------------------------------------------------ 全国ページ
def hub_page(A):
    url = ROOT
    title = 'クラフトビール予報｜47都道府県のクラフトビール指数を、天気と暦で毎日計算｜HIROSHIMA NOH BREWERY'
    desc = 'その日、ビールがどれだけ出るか。気象庁の予報・平年値と、総務省「家計調査」の日ごとの支出（2019〜2026年の2,861日分）から計算した「クラフトビール指数」を、47都道府県ごとに、きょう・1週間・12か月先まで。計算のしかたと出典も公開しています。'
    items = faq_items_hub()
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'ja', 'isPartOf': {'@id': SITE + '/#website'},
         'publisher': {'@id': SITE + '/#brewery'}, 'author': {'@id': SITE + '/#brewery'}, 'datePublished': '2026-12-28', 'dateModified': UPDATED,
         'primaryImageOfPage': {'@type': 'ImageObject', 'url': ROOT + A['og'], 'width': 1200, 'height': 630}, 'breadcrumb': {'@id': url + '#breadcrumb'}, 'mainEntity': {'@id': url + '#app'}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'ホーム', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': 'クラフトビール予報', 'item': url}]},
        {'@type': 'WebApplication', '@id': url + '#app', 'name': 'クラフトビール予報', 'url': url, 'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Web', 'inLanguage': 'ja', 'isAccessibleForFree': True,
         'description': '47都道府県の「クラフトビール指数」を、きょう・1週間・12か月先まで表示。画像・CSV・カレンダーへの保存と、シェアができます。', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'JPY'}, 'provider': {'@id': SITE + '/#brewery'}},
        {'@type': 'Dataset', '@id': url + '#dataset', 'name': 'クラフトビール指数（47都道府県・月別・平年値）と計算の係数', 'url': url + '#monthly', 'inLanguage': 'ja',
         'description': '気象庁の平年値（1991〜2020年）と、総務省「家計調査」の日別支出（2019年1月〜2026年10月）から計算した、47都道府県・月ごとのクラフトビール指数（各都道府県の平年の年平均の日＝100）。計算に使った係数（曜日、祝日、年末年始、気温、雨）と、都道府県別のビールの統計もふくみます。',
         'creator': {'@id': SITE + '/#brewery'}, 'publisher': {'@id': SITE + '/#brewery'}, 'dateModified': MODEL_DATE, 'temporalCoverage': '2019-01-01/2026-10-31', 'spatialCoverage': {'@type': 'Country', 'name': '日本'},
         'keywords': ['クラフトビール', 'ビール', 'ビール指数', '気温', '天気', '需要予測', '都道府県', '家計調査', '平年値'],
         'variableMeasured': ['クラフトビール指数（家で飲む）', 'クラフトビール指数（お店で飲む）', '平年の最高気温', '真夏日の日数', 'ビールの支出金額', '成人1人当たりビール消費量'],
         'isBasedOn': ['https://www.e-stat.go.jp/stat-search/files?toukei=00200561&tstat=000000330001', 'https://www.data.jma.go.jp/stats/etrn/index.php', 'https://www.stat.go.jp/data/kakei/5.html', 'https://www.nta.go.jp/taxes/sake/shiori-gaikyo/shiori/2026/index.htm'],
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': ROOT + 'data/craft-beer-index-monthly.csv'}, {'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': ROOT + 'data/beer-stats-by-prefecture.csv'}, {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': ROOT + 'data/craft-beer-index-model.json'}]},
        {'@type': 'Dataset', '@id': url + '#dataset-today', 'name': 'クラフトビール指数（47都道府県・きょうから1週間、毎朝更新）', 'url': url + '#today', 'inLanguage': 'ja', 'isAccessibleForFree': True,
         'description': '気象庁の予報と暦から毎朝計算する、47都道府県のクラフトビール指数（その県の平年の平均的な日＝100）。きょうからの7日ぶんの指数と、計算に使った天気・最高気温・降水確率をふくみます。',
         'creator': {'@id': SITE + '/#brewery'}, 'publisher': {'@id': SITE + '/#brewery'}, 'dateModified': UPDATED, 'temporalCoverage': UPDATED, 'spatialCoverage': {'@type': 'Country', 'name': '日本'},
         'keywords': ['クラフトビール', 'ビール指数', '予報', '天気', '都道府県', '需要予測'],
         'variableMeasured': ['クラフトビール指数（家で飲む）', 'クラフトビール指数（お店で飲む）', '最高気温の予報', '降水確率の予報'],
         'isBasedOn': ['https://www.jma.go.jp/bosai/forecast/', 'https://www.data.jma.go.jp/stats/etrn/index.php', 'https://www.e-stat.go.jp/stat-search/files?toukei=00200561&tstat=000000330001'],
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': ROOT + 'data/' + TODAY_CSV}, {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': ROOT + 'data/' + TODAY_JSON}]},
        faq_ld(items, url)]}
    b, o = M['beer'], M['out']
    nb = NAT['beer']
    tiles = ''.join(f'<button type="button" class="tile w3" data-slug="{p["slug"]}" style="--c:{TILE[p["slug"]][0]};--r:{TILE[p["slug"]][1]}">{short(p)}<b>—</b></button>' for p in PREFS)
    body = f'''<body data-page="hub" data-params="/beer-forecast/data/{A['params']}" data-today="/beer-forecast/data/{TODAY_JSON}">
{header()}
<main id="main">
  <section class="hero" aria-labelledby="h-hero"><div class="wrap">
    <div class="hero-grid">
      <div class="hero-txt">
        <p class="plan">HIROSHIMA NOH BREWERY の特別企画</p>
        <h1 id="h-hero"><span class="ib">クラフトビール</span><span class="ib">予報</span><small>天気と暦でよむ、47都道府県の「クラフトビール指数」</small></h1>
        <p class="lede">その日、ビールがどれだけ出るか。気象庁の予報と平年値、総務省「家計調査」の日ごとの支出（2,861日分）から計算して、毎日お届けします。</p>
        <p class="for">クラフトビールを扱う全国のお店・酒販店・醸造所の、仕入れと仕込みの目安に。<a href="#trade">使い方を見る</a></p>
        <div class="picker"><label>都道府県をえらぶ{pref_select('hiroshima')}</label><button type="button" id="bf-geo">現在地から選ぶ</button></div>
        <p class="note"><a id="bf-more" href="/beer-forecast/hiroshima/">広島県のくわしいページ（月ごとの表・統計）</a></p>
      </div>
      {card_block()}
    </div>
  </div></section>
  {week_block()}
  {trade_block()}
  {cal_block()}
  <section class="sec" id="bf-japan" aria-labelledby="h-japan"><div class="wrap">
    <h2 id="h-japan">全国のきょう・あす</h2>
    <p class="lead">天気が、ビールの出方をどれだけ動かすか。平年の天気とくらべた増減を、47都道府県で並べました。県を押すと、その県の予報に切りかわります。</p>
    <div class="maphead"><p id="bf-map-cap">天気による増減</p><div class="modes" id="bf-map-day" role="group" aria-label="表示する日"><button type="button" data-d="0" aria-pressed="true">きょう</button><button type="button" data-d="1" aria-pressed="false">あす</button></div></div>
    <div class="jmap needs-js" id="bf-map">{tiles}</div>
    <ul class="legend" id="bf-leg-w"><li><i class="w1"></i>−5%以下</li><li><i class="w2"></i>−5〜−1.5%</li><li><i class="w3"></i>ほぼ平年どおり</li><li><i class="w4"></i>+1.5〜+5%</li><li><i class="w5"></i>+5%以上</li></ul>
    <ul class="legend" id="bf-leg-l" hidden>{''.join(f'<li><i class="l{i}"></i>{LV[i]}</li>' for i in range(1, 6))}</ul>
    <p class="note">数字は、気温と雨による増減です（平年の天気の日とくらべて）。曜日や行事をふくめた指数は、県を押すと上のカードに出ます。<span id="bf-map-st">気象庁の予報を読みこむと、順に表示されます。</span></p>
    <div class="ranks" id="bf-ranks">
      <div><h3>天気が後押しする県</h3><ol class="rank" id="bf-rank-hi"></ol></div>
      <div><h3>天気で控えめになる県</h3><ol class="rank" id="bf-rank-lo"></ol></div>
    </div>
    <p class="note">「お店で飲む」に切りかえると、全国共通の指数を表示します（お店で飲む量は、天気との関係がはっきりしなかったため）。</p>
    <div class="nation" id="today">
      <h3>47都道府県の1週間</h3>
      <p class="lead" id="bf-nation">{slot('nation')}</p>
      <div class="tbl tall" tabindex="0" role="region" aria-label="47都道府県の1週間のクラフトビール指数（縦と横にスクロールできます）"><table class="data" id="bf-t47">{slot('t47', '<tbody><tr><td>気象庁の予報を読みこむと、一覧が出ます。</td></tr></tbody>')}</table></div>
      <p class="note">この一覧は、毎朝、気象庁の5時の発表をもとに作り直しています。県名を押すと、その県のページへ。表計算ソフトやプログラムで使うときは、<a href="/beer-forecast/data/{TODAY_CSV}" download>CSV</a>・<a href="/beer-forecast/data/{TODAY_JSON}">JSON</a> をどうぞ。</p>
    </div>
  </div></section>
  <section class="sec band" id="summary" aria-labelledby="h-sum"><div class="wrap">
    <h2 id="h-sum">ひと目でわかる要点</h2>
    <ul class="keys">
      <li><b>クラフトビール指数とは</b>　その日にビールがどれだけ出るかの目安。その県の平年の平均的な日が100で、150なら約1.5倍です。</li>
      <li><b>いちばん効くのは曜日</b>　家で飲むビールの購入は、土曜が月曜の{b['dow'][5]:.1f}倍。お店で飲むお酒は、金曜が{o['dow'][4]:.1f}倍、土曜が{o['dow'][5]:.1f}倍。</li>
      <li><b>気温は26℃が境目</b>　最高気温1℃につき、26℃までは+{b['pT']:.1f}%、26℃をこえると+{b['pT26']:.1f}%。</li>
      <li><b>雨の日は約{abs(b['rain']):.0f}%減</b>　ただし、お店で飲む量は天気では動きませんでした。</li>
      <li><b>一年の山は年の瀬</b>　12月29日〜31日は、ふだんの日の{nb['top'][2][2]/100:.1f}〜{nb['top'][0][2]/100:.1f}倍。夏はお盆、初夏は父の日。</li>
      <li><b>もとのデータ</b>　総務省「家計調査」の日別支出（2019年1月〜2026年10月）と、気象庁の観測・平年値・予報。</li>
    </ul>
  </div></section>
  {findings()}
  {month_table()}
  {stats_section()}
  {method_section()}
  {faq_block(items)}
  <section class="sec noprint" id="prefs" aria-labelledby="h-prefs"><div class="wrap">
    <h2 id="h-prefs">都道府県ごとのページ</h2>
    <p class="lead">県ごとの月別の指数、気候の平年値、ビールの統計をまとめています。</p>
    <div style="margin-top:22px">{all_prefs_block()}</div>
  </div></section>
  {cta_block()}
</main>
{footer()}
{scripts(A['js'], A['params'])}
{sorter_js()}
</body>
</html>'''
    return head(title, desc, url, ROOT + A['og'], 'クラフトビール予報。47都道府県のクラフトビール指数', jsonld(ld), A['css'], A['font']) + '\n' + body


# ------------------------------------------------------------ 都道府県ページ
def pref_text(p, f):
    R = F['rank']
    nat_a = [x for x in R['beer_amt'] if x[0] == '全国'][0][1]
    nat_i = [x for x in R['insyu'] if x[0] == '全国'][0][1]
    name, cap, city = p['name'], p['cap'], f['city']
    mo = f['month']
    best, worst = f['best'], f['worst']
    summer_m = 8 if mo[7] >= mo[6] else 7
    s1 = f'{name}の指数がいちばん高い月は{best}月（{round(mo[best-1])}）、いちばん低い月は{worst}月（{round(mo[worst-1])}）です。夏の山は{summer_m}月（{round(mo[summer_m-1])}）。指数160以上の「とても出る日」は、2027年の暦で年に{f["n160"]}日あります。'
    if f['d30'] >= 60:
        s2 = f'{cap}の真夏日（最高気温30℃以上）は、平年で年に{n1(f["d30"])}日。猛暑日（35℃以上）は{n1(f["d35"])}日です。8月上旬の平年の最高気温は{n1(f["tn_aug4"])}℃で、26℃をこえた分は1℃につき約1.9%、指数を押し上げます。'
    elif f['d30'] >= 30:
        s2 = f'{cap}の真夏日（最高気温30℃以上）は、平年で年に{n1(f["d30"])}日、猛暑日（35℃以上）は{n1(f["d35"])}日。8月上旬の平年の最高気温は{n1(f["tn_aug4"])}℃です。26℃をこえると、1℃につき約1.9%、指数が上がります。'
    else:
        s2 = f'{cap}の真夏日（最高気温30℃以上）は、平年で年に{n1(f["d30"])}日と少なめ。8月上旬の平年の最高気温は{n1(f["tn_aug4"])}℃です。そのぶん、26℃をこえる暑い日には、ふだんとの差がはっきり出ます。'
    s3 = f'平年より5℃高い真夏の日は、指数が約{f["hot5"]:.0f}%上がります。雨の日（1ミリ以上）は約8%下がります。{cap}で1ミリ以上の{"雨" if p["slug"]=="okinawa" else "雨や雪"}が降る日は、平年で年に{n1(f["rain1"])}日です。'
    a, q, i = f['beer_amt'], f['beer_qty'], f['insyu']
    ratio = a[1] / nat_a
    cmp_ = f'全国平均（{yen(nat_a)}円）の{ratio:.2f}倍' if ratio >= 1.005 else (f'全国平均（{yen(nat_a)}円）の{ratio*100:.0f}%' if ratio <= 0.995 else f'全国平均（{yen(nat_a)}円）とほぼ同じ')
    t1 = f'総務省「家計調査」（2023〜2025年平均）では、{city}の1世帯当たりのビールの支出は年に{yen(a[1])}円。52都市の中で{a[0]}位で、{cmp_}です。購入量は年に{q[1]:.2f}リットル（{q[0]}位）。'
    t2 = f'お店で飲むお酒をふくむ外食の飲酒代は、年に{yen(i[1])}円で{i[0]}位（全国平均は{yen(nat_i)}円）。'
    if f['nta_beer'] is not None:
        t3 = f'国税庁の統計（令和6年度）では、{name}の成人1人当たりのビールの消費量は年に{f["nta_beer"]:.1f}リットル。沖縄県をのぞく46都道府県の中で{f["nta_rank"]}位です（全国平均は{R["nta_avg"][0]}リットル）。'
    else:
        t3 = '国税庁の「成人1人当たりの酒類販売（消費）数量表」（令和6年度）には、沖縄県の値は載っていません。'
    return s1, s2, s3, t1, t2, t3


def pref_page(p, A):
    f = F['pref'][p['slug']]
    name, cap, city, slug = p['name'], p['cap'], f['city'], p['slug']
    url = ROOT + slug + '/'
    mo = f['month']
    a = f['beer_amt']
    title = f'{name}のクラフトビール予報｜きょう・1週間・12か月の指数と、気候・ビールの統計｜HIROSHIMA NOH BREWERY'
    desc = f'{name}（{cap}）のクラフトビール指数を、気象庁の予報と平年値、総務省「家計調査」から毎日計算。指数がいちばん高い月は{f["best"]}月、真夏日は平年{n1(f["d30"])}日。{city}のビールの支出は年{yen(a[1])}円で、52都市中{a[0]}位（2023〜2025年平均）。'
    s1, s2, s3, t1, t2, t3 = pref_text(p, f)
    nta_ans = t3
    items = [
        (f'{name}のクラフトビール指数は、何をもとに計算していますか？', f'{cap}（県庁所在地）の気温と雨です。きょう・あすは気象庁の府県天気予報、あさって以降は週間天気予報、その先は平年値（1991〜2020年）を使います。そこに、総務省「家計調査」から求めた曜日・祝日・季節の効果を掛けあわせ、{name}の平年の年平均の日が100になるようにそろえています。'),
        (f'{name}で、ビールがいちばん出るのはいつですか？', f'月でいえば{f["best"]}月（平年の指数{round(mo[f["best"]-1])}）で、とくに12月29日〜31日が高くなります。夏は{8 if mo[7] >= mo[6] else 7}月（{round(max(mo[6], mo[7]))}）。曜日では土曜と日曜、次いで金曜です。いちばん低いのは{f["worst"]}月（{round(mo[f["worst"]-1])}）です。'),
        (f'{name}は、ビールをよく飲む県ですか？', t1 + nta_ans),
    ]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': title, 'description': desc, 'inLanguage': 'ja', 'isPartOf': {'@id': SITE + '/#website'},
         'publisher': {'@id': SITE + '/#brewery'}, 'author': {'@id': SITE + '/#brewery'}, 'datePublished': '2026-12-28', 'dateModified': UPDATED,
         'primaryImageOfPage': {'@type': 'ImageObject', 'url': ROOT + A['ogp'][slug], 'width': 1200, 'height': 630}, 'breadcrumb': {'@id': url + '#breadcrumb'},
         'about': {'@type': 'AdministrativeArea', 'name': name, 'containedInPlace': {'@type': 'Country', 'name': '日本'}}, 'isBasedOn': {'@id': ROOT + '#dataset'}},
        {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'ホーム', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': 'クラフトビール予報', 'item': ROOT}, {'@type': 'ListItem', 'position': 3, 'name': name, 'item': url}]},
        faq_ld(items, url)]}
    rows = ''.join(f'<tr><th scope="row">{m+1}月</th><td class="k l{level(mo[m])}">{round(mo[m])}</td><td>{LV[level(mo[m])]}</td><td>{n1(f["tmax_m"][m])}</td><td>{n1(f["rain1_m"][m])}</td></tr>' for m in range(12))
    wknote = f'{name}の週間天気予報は、気温の地点が{f["wk"]}です。あさって以降の気温は{f["wk"]}の予報をそのまま表示し、指数は「{f["wk"]}の予報と平年値の差」を{cap}の平年値にあてはめて計算しています。' if f['wk'] else ''
    nta_dd = f'{f["nta_beer"]:.1f}<small>L／{f["nta_rank"]}位</small>' if f['nta_beer'] is not None else '—<small>表になし</small>'
    local = slug == 'hiroshima'
    local_p = '<p>HIROSHIMA NOH BREWERY は、広島県三次市吉舎町の醸造所です。広島県内で飲める・買えるお店は、<a href="' + SITE + '/eatbuy/">お店の一覧</a>にまとめています。</p>' if local else ''
    body = f'''<body data-page="pref" data-pref="{slug}" data-params="/beer-forecast/data/{A['params']}" data-today="/beer-forecast/data/{TODAY_JSON}">
{header()}
<main id="main">
  <div class="wrap"><nav class="crumb" aria-label="現在の場所"><a href="/">ホーム</a> ／ <a href="/beer-forecast/">クラフトビール予報</a> ／ {name}</nav></div>
  <section class="hero pf" aria-labelledby="h-hero"><div class="wrap">
    <div class="hero-grid">
      <div class="hero-txt">
        <p class="plan">HIROSHIMA NOH BREWERY の特別企画</p>
        <h1 id="h-hero"><span class="ib">{name}の</span><span class="ib">クラフトビール予報</span><small>{cap}の天気と暦でよむ「クラフトビール指数」</small></h1>
        <p class="lede">{name}で、その日ビールがどれだけ出るかの目安です。気象庁の予報と平年値、総務省「家計調査」の日ごとの支出から計算して、毎日お届けします。</p>
        <div class="picker"><label>ほかの都道府県をみる{pref_select(slug)}</label><a class="btn" href="/beer-forecast/">全国のページへ</a></div>
      </div>
      {card_block()}
    </div>
  </div></section>
  {week_block(wknote)}
  {cal_block()}
  <section class="sec" id="monthly" aria-labelledby="h-monthly"><div class="wrap">
    <h2 id="h-monthly">{name}の月ごとの指数と気候</h2>
    <p class="lead">{s1}</p>
    <div class="two">
      <div>{chart_pref_month(mo, f['tmax_m'])}<p class="note">棒は月ごとの平均の指数（{name}の年平均＝100）。下の数字は、{cap}の平年の最高気温（℃）。</p></div>
      <div><p>{s2}</p><p>{s3}</p></div>
    </div>
    <div class="tbl" tabindex="0" role="region" aria-label="{name}の月ごとの指数と気候（横にスクロールできます）"><table class="data">
      <caption>{name}のクラフトビール指数（家で飲む、2025〜2028年の暦で平均）と、{cap}の平年値（気象庁、1991〜2020年）。</caption>
      <thead><tr><th scope="col">月</th><th scope="col">指数</th><th scope="col">段階</th><th scope="col">最高気温の平年値（℃）</th><th scope="col">雨・雪が1ミリ以上の日数</th></tr></thead>
      <tbody>{rows}</tbody></table></div>
  </div></section>
  <section class="sec band" id="stats" aria-labelledby="h-stats"><div class="wrap">
    <h2 id="h-stats">{name}とビールの統計</h2>
    <p class="lead">{t1}</p>
    <dl class="stat">
      <div><dt>{city}のビールの支出（年・1世帯）</dt><dd>{yen(a[1])}<small>円／{a[0]}位</small></dd></div>
      <div><dt>ビールの購入量（年・1世帯）</dt><dd>{f['beer_qty'][1]:.2f}<small>L／{f['beer_qty'][0]}位</small></dd></div>
      <div><dt>外食の飲酒代（年・1世帯）</dt><dd>{yen(f['insyu'][1])}<small>円／{f['insyu'][0]}位</small></dd></div>
      <div><dt>成人1人のビール消費量（年）</dt><dd>{nta_dd}</dd></div>
      <div><dt>真夏日／猛暑日（平年）</dt><dd>{n1(f['d30'])}<small>日</small>／{n1(f['d35'])}<small>日</small></dd></div>
      <div><dt>年の平均気温（平年）</dt><dd>{n1(f['tmean'])}<small>℃</small></dd></div>
    </dl>
    <p style="margin-top:22px">{t2}{t3}</p>
    {local_p}
    <p class="note">家計調査の値は、二人以上の世帯の2023〜2025年平均で、順位は都道府県庁所在市と政令指定都市の52都市の中での順位です。市ごとの調査世帯は100前後と少ないため、年によって動きます。国税庁の値は「酒のしおり（令和8年7月）」の令和6年度の値。気候は気象庁の平年値（1991〜2020年、{cap}）。47都道府県の一覧は<a href="/beer-forecast/#stats">全国のページ</a>にあります。</p>
  </div></section>
  <section class="sec" id="method" aria-labelledby="h-method"><div class="wrap">
    <h2 id="h-method">計算のしかた</h2>
    <p class="lead">総務省「家計調査」の日ごとの支出（2019年1月〜2026年10月）から、曜日・祝日・季節・気温・雨の効果を取り出し、{cap}の平年値と気象庁の予報をあてはめています。</p>
    <p class="formula"><b>指数</b> ＝ 100 × <b>季節</b>の基準線 × <b>暦</b>の効果 × <b>気温</b>の効果 × <b>雨</b>の効果 ÷ {name}の年平均</p>
    <p>気温は、最高気温1℃につき26℃までは+{M['beer']['pT']:.1f}%、26℃をこえると+{M['beer']['pT26']:.1f}%。雨の日は約{abs(M['beer']['rain']):.0f}%少なくなります。2025年1月〜2026年10月の実績との相関は{M['holdout']['beer']['true']['corr']:.2f}でした。式・係数・出典・注意点は、<a href="/beer-forecast/#method">全国のページの「計算のしかた」</a>にすべて載せています。</p>
    <p class="note">出典：気象庁ホームページ、総務省統計局、国税庁。これらの資料を HIROSHIMA NOH BREWERY が加工・計算して作成しました。指数は目安であり、実際の販売数量を約束するものではありません。</p>
  </div></section>
  {faq_block(items)}
  <section class="sec band noprint" id="prefs" aria-labelledby="h-prefs"><div class="wrap">
    <h2 id="h-prefs">ほかの都道府県</h2>
    <div style="margin-top:22px">{all_prefs_block(slug)}</div>
    <p><a href="/beer-forecast/">全国の地図と、データでわかったこと</a></p>
  </div></section>
  {cta_block(local)}
</main>
{footer()}
{scripts(A['js'], A['params'])}
</body>
</html>'''
    return head(title, desc, url, ROOT + A['ogp'][slug], f'{name}のクラフトビール予報', jsonld(ld), A['css'], A['font']) + '\n' + body


# ------------------------------------------------------------ データファイル
def data_files():
    out = {}
    s = io.StringIO()
    w = csv.writer(s, lineterminator='\r\n')
    w.writerow(['都道府県コード', '都道府県', '観測地点'] + [f'{m}月' for m in range(1, 13)] + ['真夏日の日数（平年）', '猛暑日の日数（平年）'])
    for p in PREFS:
        f = F['pref'][p['slug']]
        w.writerow([p['jis'], p['name'], p['cap']] + [round(v) for v in f['month']] + [f['d30'], f['d35']])
    out['craft-beer-index-monthly.csv'] = '\ufeff' + s.getvalue() + '\r\n"クラフトビール指数（家で飲む）の月平均。各都道府県の平年の年平均の日＝100。2025〜2028年の暦で平均。"\r\n"出典：気象庁「平年値（1991〜2020年）」、総務省統計局「家計調査」をもとに HIROSHIMA NOH BREWERY が計算。 ' + ROOT + '"\r\n'
    s = io.StringIO()
    w = csv.writer(s, lineterminator='\r\n')
    w.writerow(['都道府県コード', '都道府県', '県庁所在市', 'ビールの支出（円/年）', '支出の順位（52都市中）', 'ビールの購入量（L/年）', '購入量の順位', '外食の飲酒代（円/年）', '飲酒代の順位', '成人1人のビール消費量（L/年）', '消費量の順位（46都道府県中）', '年平均気温（℃）', '真夏日（日/年）', '猛暑日（日/年）', '雨雪1mm以上の日数（日/年）'])
    for p in PREFS:
        f = F['pref'][p['slug']]
        w.writerow([p['jis'], p['name'], f['city'], int(f['beer_amt'][1]), f['beer_amt'][0], f['beer_qty'][1], f['beer_qty'][0], int(f['insyu'][1]), f['insyu'][0], f['nta_beer'] if f['nta_beer'] is not None else '', f['nta_rank'] or '', f['tmean'], f['d30'], f['d35'], f['rain1']])
    out['beer-stats-by-prefecture.csv'] = '\ufeff' + s.getvalue() + '\r\n"出典：総務省統計局「家計調査（二人以上の世帯）」2023〜2025年平均／国税庁「酒のしおり（令和8年7月）」令和6年度／気象庁「平年値（1991〜2020年）」。 ' + ROOT + '"\r\n'
    b, o = M['beer'], M['out']
    model = {
        'name': 'クラフトビール指数（HIROSHIMA NOH BREWERY「クラフトビール予報」）', 'url': ROOT, 'version': P['v'], 'updated': MODEL_DATE,
        'definition': '指数 = 100 × exp( base(旬) + calendar(日付) + f(最高気温) − f(全国の平年の最高気温) + rho × (雨の確率 − 全国の平年の雨の日の割合) − norm(都道府県) )。f(T) = bT×T + bT26×max(0, T−26)。各都道府県の平年の年平均の日が100。',
        'data': {'household_survey': '総務省統計局 家計調査（二人以上の世帯）第6-16表 日別支出「ビール」「飲酒代」 2019-01-01〜2026-10-31', 'weather': '気象庁 過去の気象データ（全国10都市を家計調査の地方別世帯数で加重）、平年値 1991〜2020年、府県天気予報・週間天気予報',
                 'n_days_beer': b['n'], 'n_days_out': o['n'], 'r2_within_month_beer': round(b['r2'], 4), 'r2_within_month_out': round(o['r2'], 4)},
        'validation': {'method': '2024年までで推定し、2025-01-01〜2026-10-31を予測', 'beer': {k: (round(v, 4) if isinstance(v, float) else v) for k, v in M['holdout']['beer']['true'].items()}, 'out': {k: (round(v, 4) if isinstance(v, float) else v) for k, v in M['holdout']['out']['false'].items()}},
        'levels': {'1': '静かな日（75未満）', '2': 'ふだんの日（75〜94）', '3': 'やや出る日（95〜119）', '4': 'よく出る日（120〜159）', '5': 'とても出る日（160以上）'},
        'coefficients': {k: {x: P[k][x] for x in ('dow', 'hol_wd', 'prehol', 'ren', 'fathers_sun', 'fathers_sat', 'special', 'group', 'dom', 'base', 'bT', 'bT26', 'rho', 'norm', 'calmean')} for k in ('beer', 'out')},
        'notes': {'fathers': '父の日（6月の第3日曜）とその前日の対数効果。お店（out）は、データが4回分と少ないので0（入れていない）', 'prehol': '月〜木曜で、翌日が祝日のときの対数効果', 'ren': '3連休（月曜が祝日）の [金, 土, 日] の対数効果。年末年始・お盆・大型連休・クリスマスの期間には足さない', 'dow': '月〜日（月曜=0）の対数効果', 'special': '月日(MMDD)ごとの対数効果', 'group': '年末(ye)・正月(ny)・お盆(obon)・大型連休(gw)・クリスマス(xmas)の期間に、土日／金曜が重なったときの補正 [土日, 金曜]', 'dom': '月の中の日にち（1〜31日）の対数効果', 'base': '36の旬（各月の上・中・下旬）の基準線。knots は年初からの日数', 'beer': '家で飲む＝家計調査「ビール」', 'out': 'お店で飲む＝家計調査 外食「飲酒代」（天気の係数は0）'},
        'knots': P['knots'], 'knotT': P['knotT'], 'groups': P['groups'], 'national_normal_tmax': P['tnat'], 'national_rain_day_share': P['rnat'],
        'prefectures': [{'code': p['jis'], 'name': p['name'], 'point': p['cap'], 'norm': p['norm'], 'rain_day_share': p['rain'], 'normal_tmax': p['tx']} for p in PREFS],
        'sources': ['https://www.e-stat.go.jp/stat-search/files?toukei=00200561&tstat=000000330001', 'https://www.data.jma.go.jp/stats/etrn/index.php', 'https://www.jma.go.jp/bosai/forecast/'],
        'credit': '出典：気象庁ホームページ、総務省統計局。これらを HIROSHIMA NOH BREWERY（株式会社なちゅbio）が加工・計算。指数は目安であり、実際の販売数量を約束するものではありません。'}
    out['craft-beer-index-model.json'] = json.dumps(model, ensure_ascii=False, separators=(',', ':'))
    return out


def main():
    if os.path.exists(BF):
        shutil.rmtree(BF)
    js = '\n'.join(open(os.path.join(HERE, 'src', x), encoding='utf-8').read() for x in ('core.js', 'view.js', 'app.js'))
    params = json.dumps(P, ensure_ascii=False, separators=(',', ':'))
    A = {'js': hashed('app.js', js), 'params': hashed('params.json', params)}
    fontdir = os.path.join(HERE, 'font')
    fonts = sorted(x for x in os.listdir(fontdir) if x.endswith('.woff2')) if os.path.isdir(fontdir) else []
    A['font'] = fonts[0] if fonts else 'serif.woff2'
    css = open(os.path.join(HERE, 'src/app.css'), encoding='utf-8').read().replace('__SERIF__', A['font'])
    A['css'] = hashed('app.css', css)
    ogdir = os.path.join(HERE, 'og')
    A['og'] = 'og/' + ([x for x in os.listdir(ogdir) if x.startswith('index')][0] if os.path.isdir(ogdir) and any(x.startswith('index') for x in os.listdir(ogdir)) else 'index.jpg')
    A['ogp'] = {p['slug']: 'og/' + ([x for x in os.listdir(ogdir) if x.startswith(p['slug'] + '-') or x == p['slug'] + '.jpg'][0] if os.path.isdir(ogdir) and any(x.startswith(p['slug'] + '-') or x == p['slug'] + '.jpg' for x in os.listdir(ogdir)) else p['slug'] + '.jpg') for p in PREFS}
    write(os.path.join(BF, A['js']), js)
    write(os.path.join(BF, A['css']), css)
    write(os.path.join(BF, 'data', A['params']), params)
    for name, text in data_files().items():
        write(os.path.join(BF, 'data', name), text)
    if fonts:
        os.makedirs(os.path.join(BF, 'font'), exist_ok=True)
        shutil.copy(os.path.join(fontdir, A['font']), os.path.join(BF, 'font', A['font']))
    topdir = os.path.join(HERE, 'topfont')          # トップページの入口で使う、補いの字（make_top_font.py が作る）
    if os.path.isdir(topdir):
        os.makedirs(os.path.join(BF, 'font'), exist_ok=True)
        for x in sorted(os.listdir(topdir)):
            if x.endswith('.woff2'): shutil.copy(os.path.join(topdir, x), os.path.join(BF, 'font', x))
    if os.path.isdir(ogdir):
        os.makedirs(os.path.join(BF, 'og'), exist_ok=True)
        for x in os.listdir(ogdir):
            shutil.copy(os.path.join(ogdir, x), os.path.join(BF, 'og', x))
    write(os.path.join(BF, 'index.html'), hub_page(A))
    for p in PREFS:
        write(os.path.join(BF, p['slug'], 'index.html'), pref_page(p, A))
    json.dump(A, open(os.path.join(HERE, 'assets.json'), 'w'), ensure_ascii=False)
    tot = sum(os.path.getsize(os.path.join(dp, fn)) for dp, _, fns in os.walk(BF) for fn in fns)
    print('built', BF, 'files', sum(len(fns) for _, _, fns in os.walk(BF)), 'bytes', tot, 'hub', os.path.getsize(os.path.join(BF, 'index.html')), 'pref', os.path.getsize(os.path.join(BF, 'hiroshima/index.html')), A['js'], A['css'], A['params'])


if __name__ == '__main__':
    main()
