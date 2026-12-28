# クラフトビール予報（/beer-forecast/）をつくる道具

公開しているページは `public_html/beer-forecast/` にあります（全国ページ1 + 都道府県ページ47）。
このフォルダーは、そのページと計算式をつくり直すための道具です。**ここのファイルはサーバーには入りません。**

## しくみ（ひとことで）

- 指数 ＝ 100 × 季節の基準線 × 暦の効果 × 気温の効果 × 雨の効果 ÷ その県の年平均
- 「家で飲む」は総務省 家計調査の日別支出「ビール」（2019-01〜2026-10）、「お店で飲む」は外食の「飲酒代」（2023-01〜2026-10）から、回帰分析で係数を出しています。
- 都道府県の差は、県庁所在地の平年値（気象庁 1991〜2020年）と、気象庁の予報から来ます。どの県も、平年の年平均の日が100です。
- 予報は、ページを開いた人のブラウザーが気象庁のサイトから直接読みます（サーバー側の処理はなし）。
- ページは静的なHTMLです。`public_html` に `.php` や `.` で始まるファイルがあると自動反映が止まるので、入れません。

## ページだけ直すとき（文言・デザイン）

```
cd tools/beer-forecast/site
mkdir -p og && cp ../../../public_html/beer-forecast/og/*.jpg og/     # シェア用の画像を作り直さないとき
python3 build.py /tmp/bf-dist                                          # /tmp/bf-dist/beer-forecast/ にできる
python3 make_font.py && python3 build.py /tmp/bf-dist                  # 見出しの字が変わったら（下の「書体」を参照）
node test/test_core.js                                                 # 画面の計算が、もとの式と同じか
rm -rf ../../../public_html/beer-forecast && cp -r /tmp/bf-dist/beer-forecast ../../../public_html/
```

- 文章とHTMLは `build.py` と `gen_common.py`、画面の動きは `src/app.js`、計算は `src/core.js`、見た目は `src/app.css`。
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

## 決めたこと（2026-12-28）

- 境目の温度は最高気温26℃。25〜30℃のどこでも、あてはまりはほぼ同じでした（ページにも書いています）。
- 「お店で飲む」は、気温・雨の効果がはっきりしなかったので、暦だけで計算。父の日もはっきりしなかったので0（`export_params.py` の `OUT_NOBASE`）。
- 税率や価格が変わった前後の6つの期間は、式づくりから外しています（`step1.py` の `shock_mask`）。
- 検証: 2024年までで式をつくり、2025-01〜2026-10 を予測。家で飲む 相関0.83・誤差の中央値12%、お店で飲む 相関0.81・19%。

## 出典

気象庁ホームページ、総務省統計局（家計調査）、国税庁（酒のしおり）。これらを加工して作成しています。
