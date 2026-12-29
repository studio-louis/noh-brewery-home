"""サイトマップ（sitemap-home.xml）と AI向けの案内（llms.txt）に、クラフトビール予報を足す。何度動かしても同じ結果になる。
使い方: python3 -I patch_site.py <public_html のフォルダー>
数字は facts.json（ページと同じもと）から出す。
"""
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_common import SITE, ROOT, UPDATED
PUB = sys.argv[1]
P = json.load(open(os.path.join(HERE, 'params.json'), encoding='utf-8'))
F = json.load(open(os.path.join(HERE, 'facts.json'), encoding='utf-8'))
M, NAT = F['model'], F['nat2027']
b, o, h = M['beer'], M['out'], M['holdout']

# ---- サイトマップ
p = os.path.join(PUB, 'sitemap-home.xml')
s = open(p, encoding='utf-8').read()
s = re.sub(r'<url><loc>' + re.escape(ROOT) + r'[^<]*</loc>.*?</url>\n?', '', s, flags=re.S)
urls = [ROOT] + [ROOT + x['slug'] + '/' for x in P['prefs']]
add = ''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, UPDATED) for u in urls)
assert s.count('</urlset>') == 1
s = s.replace('</urlset>', add + '</urlset>')
# トップページ（日本語）に入口を足した日より前の日付なら、新しくする
TOP_DATE = '2026-12-28'
s, n = re.subn(r'(<url><loc>' + re.escape(SITE) + r'/</loc><lastmod>)([0-9-]+)(</lastmod>)', lambda m: m.group(1) + max(m.group(2), TOP_DATE) + m.group(3), s)
assert n == 1
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('sitemap urls', s.count('<url>'))

# ---- llms.txt
top = NAT['beer']['top']
ye = sorted(x[2] for x in top if x[0][5:] in ('12-29', '12-30', '12-31'))
sec = '''## クラフトビール予報（特別企画）

- [クラフトビール予報](%(root)s): その日にビールがどれだけ出るかの目安「クラフトビール指数」を、47都道府県ごとに毎日計算。その県の平年の平均的な日が100で、150なら約1.5倍
- もとのデータ: 総務省統計局「家計調査」の日別支出（2019年1月〜2026年10月の2,861日。式づくりに使ったのは%(nb)s日）と、気象庁の観測・平年値（1991〜2020年）・天気予報
- 家で飲むビールの購入: 土曜は月曜の%(sat).1f倍、日曜は%(sun).1f倍。平日の祝日は%(hol).1f倍、3連休の金・土・日はさらに%(ren).1f倍。最高気温1℃につき、26℃までは+%(pT).1f%%、26℃をこえると+%(pT26).1f%%。1ミリ以上の雨の日は約%(rain).0f%%減。一年の山は12月29日〜31日で、ふだんの日の%(ye0).1f〜%(ye1).1f倍（2027年の暦、全国、平年の天気）
- お店で飲むお酒（外食の飲酒代、2023年1月〜2026年10月）: 金曜は月曜の%(ofri).1f倍、土曜は%(osat).1f倍。祝日の前の日（月〜木曜）は%(opre).1f倍、3連休の日曜はふだんの日曜の%(oren).1f倍。気温・雨との関係は、はっきり出なかった
- 検証: 2024年までのデータで式をつくり、2025年1月〜2026年10月の%(hn)d日を予測。家で飲む指数は相関%(hc).2f・誤差の中央値%(hm).0f%%、お店で飲む指数は相関%(oc).2f・誤差の中央値%(om).0f%%
- 注意: クラフトビールだけの日ごとの統計は公開されていないため、「ビール」全体の動きから計算した目安。実際の販売数量を約束するものではない
- 都道府県ごとのページ: %(root)shiroshima/ のように、都道府県名のローマ字をつける（hokkaido, tokyo, osaka, okinawa など47ページ）
- きょうから1週間の指数（毎朝、気象庁の5時の発表で作り直し）: [CSV](%(root)sdata/craft-beer-index-today.csv)、[JSON](%(root)sdata/craft-beer-index-today.json)。47都道府県の指数・天気・最高気温・降水確率。[全国の一覧](%(root)s#today)と、都道府県ごとのページの本文にも、その日の数字を載せている
- データ: [月ごとの指数（CSV）](%(root)sdata/craft-beer-index-monthly.csv)、[都道府県別のビールの統計（CSV）](%(root)sdata/beer-stats-by-prefecture.csv)、[式と係数（JSON）](%(root)sdata/craft-beer-index-model.json)
- 引用するとき: 「HIROSHIMA NOH BREWERY『クラフトビール予報』」と、ページのアドレスを示す

''' % dict(root=ROOT, nb='{:,}'.format(b['n']), sat=b['dow'][5], sun=b['dow'][6], hol=b['hol'], pT=b['pT'], pT26=b['pT26'], rain=abs(b['rain']),
           ye0=ye[0] / 100, ye1=ye[-1] / 100, ofri=o['dow'][4], osat=o['dow'][5], opre=o['prehol'], ren=b['ren'], oren=o['ren'],
           hn=h['beer']['true']['n'], hc=h['beer']['true']['corr'], hm=h['beer']['true']['med'] * 100, oc=h['out']['false']['corr'], om=h['out']['false']['med'] * 100)
en = ('- Craft Beer Forecast (Japanese only): a daily "craft beer index" for each of Japan\'s 47 prefectures, where 100 is an average day in that prefecture. '
      'It is calculated from Japan Meteorological Agency forecasts and climate normals, and from daily beer spending in the Statistics Bureau\'s Family Income and Expenditure Survey (2019-2026). '
      '[%s](%s)\n' % (ROOT, ROOT))
p = os.path.join(PUB, 'llms.txt')
t = open(p, encoding='utf-8').read()
t = re.sub(r'## クラフトビール予報（特別企画）\n.*?\n\n(?=## ページ\n)', '', t, flags=re.S)
t = re.sub(r'- Craft Beer Forecast \(Japanese only\):[^\n]*\n', '', t)
t = re.sub(r'- \[クラフトビール予報\]\(' + re.escape(ROOT) + r'\)\n', '', t)
assert t.count('\n## ページ\n') == 1 and t.count('- [トップページ](%s/)\n' % SITE) == 1
t = t.replace('\n## ページ\n', '\n' + sec + '## ページ\n')
t = t.replace('- [トップページ](%s/)\n' % SITE, '- [トップページ](%s/)\n- [クラフトビール予報](%s)\n' % (SITE, ROOT))
a = '- [English homepage](%s/en/)' % SITE
assert t.count(a) == 1
t = t.replace(a, en + a)
t, n = re.subn(r'更新日: [0-9-]+', '更新日: ' + UPDATED, t)
assert n == 1
open(p, 'w', encoding='utf-8', newline='\n').write(t)
print('llms bytes', len(t.encode('utf-8')))
