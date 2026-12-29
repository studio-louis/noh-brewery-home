# クラフトビール予報（/beer-forecast/）をつくる道具

公開しているページは `public_html/beer-forecast/` にあります（全国ページ1 + 都道府県ページ47）。
このフォルダーは、そのページと計算式をつくり直すための道具です。**ここのファイルはサーバーには入りません。**

## しくみ（ひとことで）

- 指数 ＝ 100 × 季節の基準線 × 暦の効果 × 気温の効果 × 雨の効果 ÷ その県の年平均
- 「家で飲む」は総務省 家計調査の日別支出「ビール」（2019-01〜2026-10）、「お店で飲む」は外食の「飲酒代」（2023-01〜2026-10）から、回帰分析で係数を出しています。
- 都道府県の差は、県庁所在地の平年値（気象庁 1991〜2020年）と、気象庁の予報から来ます。どの県も、平年の年平均の日が100です。
- 画面の指数は、ページを開いた人のブラウザーが、気象庁のサイトの最新の予報を直接読んで計算します（サーバー側の処理はなし）。
- それとは別に、**毎朝、GitHub の定期実行が、その日の47都道府県の指数をページとデータファイルに書きこみます**（下の「毎朝の書き出し」）。JavaScript を動かさない検索やAIにも、その日の数字が読めるようにするためです。画面でも、最新の予報を読み終わるまでのあいだと、気象庁につながらないときに、この数字を使います。
- ページは静的なHTMLです。`public_html` に `.php` や `.` で始まるファイルがあると自動反映が止まるので、入れません。

## 毎朝の書き出し

- 設定: `.github/workflows/beer-forecast-daily.yml`。日本時間の 5:17 と 6:47（GitHub の都合で、数分〜1時間ほど遅れることがあります）。2回目は予備で、1回目ができていれば何も変えません。
- 中身: `site/daily.sh` が `site/daily.js` を動かし、変わったファイルだけを main に記録します。サーバーは5分おきに main を見て反映します。
- 書きかえるもの: 全国ページと47の県ページの `<!--d:名前-->` 〜 `<!--/d:名前-->` ではさんだところ、構造化データの更新日、`data/craft-beer-index-today.csv`・`.json`、`sitemap-home.xml` の予報ページの日付。ほかのファイルが変わっていたら、記録せずに止まります。
- 計算は画面と同じ `src/core.js`、文と表は画面と同じ `src/view.js`。だから画面の数字とずれません。
- 予報を読めない県が3つ以上ある、発表が20時間より古い、気温や指数がおかしい、のどれかなら、何も書きかえずに失敗で終わります。ページには前の日の数字が、日付つきでそのまま残ります（画面の数字は、ふだんどおり最新の予報で計算されます）。
- 動いたかどうか: リポジトリの Actions の画面か、main の記録「予報の書き出し 日付（気象庁 ○日○時発表）」。手で動かすときは、Actions の画面で「クラフトビール予報（毎朝の書き出し）」の Run workflow。
- 手もとで試すとき: `node daily.js ../../../public_html`（書きかえるだけで、記録はしません）。テストは `node test/test_daily.js ../../../public_html`（気象庁にはつなぎません）。
- **main には毎朝コミットが入ります。作業の前と、送る前に、かならず最新の main を取りこみます。**

## ページだけ直すとき（文言・デザイン）

```
cd tools/beer-forecast/site
mkdir -p og && cp ../../../public_html/beer-forecast/og/*.jpg og/     # シェア用の画像を作り直さないとき
python3 build.py /tmp/bf-dist                                          # /tmp/bf-dist/beer-forecast/ にできる
python3 make_font.py && python3 build.py /tmp/bf-dist                  # 見出しの字が変わったら（下の「書体」を参照）
node test/test_core.js                                                 # 画面の計算が、もとの式と同じか
rm -rf ../../../public_html/beer-forecast && cp -r /tmp/bf-dist/beer-forecast ../../../public_html/
node daily.js ../../../public_html                                     # きょうの数字を入れる（忘れても、main に送ると定期実行が入れます）
```

- 全国ページの「クラフトビールを扱う、全国のみなさんへ」の欄（`#trade`）と、最初の「使い方を見る」の一行は、`build.py` の `trade_block()` と `hub_page()` の `class="for"`。欄の中の倍率は `facts.json` から入ります（手で数字を書きません）。
- 上の帯（`.top`）には、`backdrop-filter`・`filter`・`transform` を付けません。中のスマホのメニュー（`position:fixed`）が帯の高さに閉じこめられ、空白だけが見えます（2026-12-29に直した不具合）。ぼかしは `.top::before` に付けています。メニューを直したら、iPhone系（WebKit）とAndroid系（Chrome）の両方で、開いて閉じるところまで確かめます。
- 文章とHTMLは `build.py` と `gen_common.py`、画面の動きは `src/app.js`、計算は `src/core.js`、画面と毎朝の書き出しで共通の文と表は `src/view.js`、見た目は `src/app.css`。
- CSS・JS・係数ファイルは、中身が変わると名前（ハッシュ）が変わります。古いファイルはサーバーに残りますが、害はありません。
- 書体: `make_font.py` は見出し用の明朝を、ページで使う字だけに絞ります（Noto Serif CJK JP SemiBold が `/usr/share/fonts/opentype/noto/` に必要）。先に `build.py` を1回動かしてから実行し、もう1回 `build.py`。
- シェア用の画像（48枚）: `make_og.py`（Noto Serif/Sans CJK と Pillow が必要）。

## トップページの入口

トップページ（`public_html/index.html`）には、次の5か所を足しています。どれも `<!-- beer-forecast:名前 -->` 〜 `<!-- /beer-forecast:名前 -->` ではさんであります。

| 名前 | 場所 |
|---|---|
| `font` | `<head>` の中。足した文で使う、トップページの書体に入っていない字（16字）の補い |
| `nav` | パソコンのメニュー「予報」 |
| `menu` | スマホのメニュー「クラフトビール予報」 |
| `block` | 「よくある質問」の前の案内 |
| `foot` | フッター「知る」の中のリンク |

- 文言は `site/top_entry.py`。変えたら `python3 make_top_font.py ../../../public_html/noh-home/1/font <Noto Sans JP の可変フォント> <Noto Serif JP の可変フォント>` で補いの字を作り直し、`build.py` → `python3 patch_top.py ../../../public_html/index.html ../../../public_html/index.html`。
  可変フォントは Google Fonts（github.com/google/fonts の `ofl/notosansjp`・`ofl/notoserifjp`）のものです。
- 入口を外すときは、はさんである5か所を消すだけです（`patch_top.py` は、もう一度動かしても同じ結果になります）。
- サイトマップ（48ページ分）と `llms.txt` の「クラフトビール予報」の節は、`python3 patch_site.py ../../../public_html` が書きます（数字はページと同じ `facts.json` から。これも、何度動かしても同じ結果）。
- トップページをほかの理由で作り直したら、最後に `patch_top.py` をかけ直します。

## 式を作り直すとき（年に1回くらい。新しい統計が出たら）

必要なもの: Python（pandas, numpy, statsmodels, jpholiday, xlrd, openpyxl, lxml）、Node.js。

1. `dl_kakei.py`（家計調査のExcelを e-Stat から）→ `parse616.py`（日別支出）→ `data/kakei616.json`
2. `dl_jma.py`（全国10都市の毎日の観測）→ `parse_obs.py` → `data/obs_daily.json`（大きいので、リポジトリには入れていません）
3. `build_daily.py` → `data/daily.csv`（全国の日ごとの表。**これがあれば、1・2を飛ばして4から動きます**）
4. `export_params.py`（回帰分析 `model3.py` を動かして係数を書き出す）→ `out/params_full.json`・`out/model_meta.json`
5. `export_client.py` → `site/params.json`・`site/test/vectors.json`
6. `facts.py` → `site/facts.json`（ページに出す数字）
7. 上の「ページだけ直すとき」へ

- 祝日は `export_params.py` が 2029年末まで書き出しています。2029年が近づいたら延ばします。
- 都市別の順位（`data/rank/rank.json`）は家計調査の「品目別都道府県庁所在市及び政令指定都市ランキング」、成人1人当たりの消費量（`data/nta/nta_pref.json`）は国税庁「酒のしおり」の表を書き写したものです。新しい年のものが出たら差しかえます。
- 平年値（`data/normals_*.json`）は、気象庁が次に更新する2031年まで変わりません。
- `panel.py` は、47市×月のデータで気温の効き方を確かめた分析です（ページの「知っておいてほしいこと」の数字）。動かすには `dl_kakei.py`・`parse41.py`・`dl_nmlym.py`・`parse_obs.py` で `data/kakei41.json`・`data/obs_monthly.json` を作ります。

## 決めたこと（2026-12-28〜29）

- 埼玉・千葉・山口は、週間予報の気温の地点（熊谷・銚子・下関）が県庁所在地とちがいます。画面とデータには気象庁の値をその地点の名前つきでそのまま出し、指数の計算にだけ「予報と平年値の差」を県庁所在地の平年値にあてはめた値を使います（`core.js` の `capT`）。自分たちで作った気温の予想は、公開しません。

- 境目の温度は最高気温26℃。25〜30℃のどこでも、あてはまりはほぼ同じでした（ページにも書いています）。
- 「お店で飲む」は、気温・雨の効果がはっきりしなかったので、暦だけで計算（気温・雨の3つを同時に検定して p=0.79）。父の日は、データが4回分（2023〜2026年）と少ないので0にしています（`export_params.py` の `OUT_NOBASE`。試算では日曜が約1.2倍。式を作り直すときに、もう一度みます）。
- 3連休（月曜が祝日）の効果 `ren`（2026-12-29に追加）: 「家で飲む」は金・土・日をまとめて1.10倍、「お店で飲む」は日曜だけ1.77倍。年末年始・お盆・大型連休・クリスマスの期間は、日付ごとの効果に入っているので足しません。金・土・日を別々にする、お店の金・土や祝日の翌日も足す、なども試しましたが、2025〜2026年の当たり方が良くならなかったので入れていません。前の式では、2025〜2026年の3連休の日曜12日で、「お店で飲む」の予測が実際の6割ほどでした（足すと9割）。
- 税率や価格が変わった前後の6つの期間は、式づくりから外しています（`step1.py` の `shock_mask`）。
- 検証: 2024年までで式をつくり、2025-01〜2026-10 を予測。家で飲む 相関0.83・誤差の中央値12%、お店で飲む 相関0.82・19%。

## 出典

気象庁ホームページ、総務省統計局（家計調査）、国税庁（酒のしおり）。これらを加工して作成しています。
