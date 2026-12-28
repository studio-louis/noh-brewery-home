# noh-brewery-home

HIROSHIMA NOH BREWERY 公式サイト（https://hiroshima-noh-brewery.com/）のトップページ（日本語・英語）です。

- `public_html/` の中身が、main に入れてから5分ほどで、サーバーの公開フォルダーに自動で入ります。
- 商品・お知らせ・お問い合わせなど、ほかのページは WordPress 側にあります。ここでは変えません。
- 前のトップページに戻すときは、`public_html/index.html` と `public_html/en/index.html` を消して main に入れます。
- `public_html/02/` は、三つ折りリーフレット「NOH TASTING COLLECTION 02」のQRから開くページです。紙に刷ったQRの行き先なので、住所（/02/）は変えません。写真や書体を変えたら、中のフォルダー `1/` の数字を変えます。1本の値段は、2027-02-01 から自動で690円に変わります。検索には出しません（noindex）。
- `/lp/b1/`・`/6lp/`・`/oem/` は、ここでは持ちません（サーバーのファイルを直接直します）。2026-12-24に計測を足す前の内容は `87e3214`、足したあとの内容は `ca0fdd5` の `public_html/` にあります。`/lp/b1/` は 2026-12-27 に20歳未満の注意書きを足しました（足したあとの内容は `2f66af6`）。`/6lp/` は同じ日に、HASSAKU SAISON と Hazy Pione の素材に小麦を足しました（足したあとの内容は `f5f5d84`）。

## 直すとき

- 先に main の最新を取り込み、ほかの人の修正を消さないようにします。
- 文章は `public_html/index.html`（日本語）と `public_html/en/index.html`（英語）を直します。
- 「よくある質問」と価格・受賞は、同じ内容がページの先頭の構造化データ（`application/ld+json`）と `public_html/llms.txt` にもあります。いっしょに直します。
- 写真・スタイル・スクリプトを変えたときは、ファイル名を変えます（サーバーと端末に1週間残るため）。
- ページの文字データ（`noh-home/1/font/`）には、使っている字だけが入っています。新しい漢字は、端末の標準の文字で表示されます。
- 内容を変えたら、`public_html/sitemap-home.xml` の日付も新しくします。
