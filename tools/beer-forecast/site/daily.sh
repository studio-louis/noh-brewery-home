#!/usr/bin/env bash
# GitHub の定期実行（.github/workflows/beer-forecast-daily.yml）から呼ばれる。
# 指数を書き出し、変わったところがあれば main に記録する。サーバーは5分おきに main を見て、自動で反映する。
# 手もとで試すときは、これではなく「node daily.js <public_html のフォルダー>」を使う。
set -euo pipefail
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then echo "これは GitHub の定期実行の中だけで動かします。手もとでは node daily.js を使ってください。"; exit 2; fi
cd "$(git rev-parse --show-toplevel)"
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
msg="$(mktemp)"
# 決めた時刻の起動（1時間に1回）のときだけ、きょうの分がもう書けていれば何もしない。
# 道具やページを直して main に送ったときと、手で動かしたときは、いつも書き直す。
once=(); if [ "${GITHUB_EVENT_NAME:-}" = "schedule" ]; then once=(--hourly); fi

for try in 1 2 3; do
  # いつも、いちばん新しい main から始める（ほかの人の変更を消さないため）
  git fetch -q --depth=1 origin main
  git reset -q --hard origin/main
  node tools/beer-forecast/site/daily.js public_html --msg "$msg" ${once[@]+"${once[@]}"}

  if [ -z "$(git status --porcelain)" ]; then echo "変わったところはありません。"; exit 0; fi
  # 決めた場所のほかが変わっていたら、記録しない
  if git status --porcelain | cut -c4- | grep -v -E '^public_html/(sitemap-home\.xml|beer-forecast/(index\.html|[a-z]+/index\.html|data/craft-beer-index-today\.(csv|json)))$'; then
    echo "予定していないファイルが変わったので、記録せずに止めます。"; exit 1
  fi
  git add public_html
  git commit -q -F "$msg"
  if git push -q origin HEAD:main; then echo "記録しました：$(cat "$msg")"; exit 0; fi
  echo "ほかの変更と重なったので、やり直します（${try}回目）"; sleep $((try * 15))
done
echo "3回やっても記録できませんでした。"; exit 1
