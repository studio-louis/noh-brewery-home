#!/usr/bin/env node
/* クラフトビール予報 — 毎朝の書き出し
   気象庁の予報を読み、47都道府県の指数を計算して、ページ（HTML）とデータファイル（CSV・JSON）に書きこむ。
   計算は画面と同じ src/core.js、文と表は画面と同じ src/view.js を使うので、画面の数字とずれない。

   使い方: node daily.js <public_html のフォルダー>
     --from <フォルダー>  気象庁のかわりに、保存した予報（<予報区の番号>.json）を読む（試し用）
     --now <時刻>         いまの時刻を指定する（試し用。例 2026-12-29T05:20:00+09:00）
     --msg <ファイル>     記録（コミット）に使う1行の文を、このファイルに書く
     --hourly             1時間に1回の起動のとき。朝5時10分より前と、きょうの5時からあとの発表で
                          全県の分がもう書けているときは、何もしないで終わる（終了コード0）

   おかしなことがあれば、何も書きかえずに終わる（終了コード1）。前の日の数字は、日付つきでそのまま残る。 */
'use strict';
const fs = require('fs'), path = require('path');
const C = require('./src/core.js'), V = require('./src/view.js');

const ROOT = 'https://hiroshima-noh-brewery.com/beer-forecast/';
const JMA = 'https://www.jma.go.jp/bosai/';
const UA = 'HIROSHIMA-NOH-BREWERY-beer-forecast/1.0 (+' + ROOT + '; mail@nachubio.com)';
const CSV = 'craft-beer-index-today.csv', JSN = 'craft-beer-index-today.json';
const HUB_PREF = 'hiroshima';        // 全国ページのカードに、はじめに出す県
const MAX_MISSING = 2;               // 予報を読めない県がこれより多いときは、書き出しをやめる
const MAX_AGE_H = 20;                // これより古い発表は使わない（前の日の17時の発表は使える）
const READY = '05:10';               // --hourly のとき、これより前は待つ（気象庁の5時の発表が出そろうまで）

const opt = {}, rest = [];
for (let i = 2; i < process.argv.length; i++) { const a = process.argv[i]; if (a === '--hourly') opt.hourly = true; else if (a.startsWith('--')) opt[a.slice(2)] = process.argv[++i]; else rest.push(a); }
if (!rest[0]) { console.error('使い方: node daily.js <public_html のフォルダー>'); process.exit(2); }
const PUB = path.resolve(rest[0]), BF = path.join(PUB, 'beer-forecast');
const nowMs = opt.now ? Date.parse(opt.now) : Date.now();
if (!isFinite(nowMs)) { console.error('--now の時刻が読めません'); process.exit(2); }

const read = f => fs.readFileSync(f, 'utf8');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const need = (ok, msg) => { if (!ok) throw new Error(msg); };
const p2 = n => String(n).padStart(2, '0');
const iso = ms => { const t = new Date(ms + 9 * 3600000); return t.toISOString().slice(0, 19) + '+09:00'; };

/* ---------- 気象庁から読む（4回まで、間をあけてやり直す） ---------- */
async function get(url, type) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { headers: { 'user-agent': UA }, signal: AbortSignal.timeout(20000) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return type === 'text' ? await r.text() : await r.json();
    } catch (e) {
      if (i >= 4) throw new Error(url + ' を読めませんでした（' + (e.message || e) + '）');
      await sleep(2000 * i * i);
    }
  }
}
async function forecastOf(pr) {
  const j = opt.from ? JSON.parse(read(path.join(opt.from, pr.office + '.json'))) : await get(JMA + 'forecast/data/forecast/' + pr.office + '.json');
  const f = C.parseForecast(pr.slug, j, nowMs);
  need(f && f.issued, '予報の中身が読めません');
  const age = (nowMs - Date.parse(f.issued)) / 3600000;
  need(age > -0.5 && age <= MAX_AGE_H, '発表の時刻が合いません（' + f.issued + '）');
  return f;
}
/* 夕方の発表には、きょうの最高気温が入っていない。そのときだけ、アメダスの実況を読む */
let latest = null;
async function observedOf(pr, today) {
  if (opt.from) return null;
  latest = latest || await get(JMA + 'amedas/data/latest_time.txt', 'text');
  if (latest.slice(0, 10) !== today) return null;
  const h = Math.floor(+latest.slice(11, 13) / 3) * 3, ymd = today.replace(/-/g, '');
  for (const hh of h >= 3 ? [h, h - 3] : [h]) {
    try {
      const j = await get(JMA + 'amedas/data/point/' + pr.am + '/' + ymd + '_' + p2(hh) + '.json'), ks = Object.keys(j).sort(), x = ks.length ? j[ks[ks.length - 1]] : null;
      if (x && x.maxTemp && x.maxTemp[0] != null) return { key: today, tmax: x.maxTemp[0], tmin: x.minTemp ? x.minTemp[0] : null };
    } catch (e) { /* 次の時間帯をためす */ }
  }
  return null;
}

/* ---------- HTML の、決めた場所だけを書きかえる ---------- */
function fill(html, key, content, file) {
  const a = '<!--d:' + key + '-->', b = '<!--/d:' + key + '-->', i = html.indexOf(a), j = html.indexOf(b);
  need(i >= 0 && j > i && html.indexOf(a, i + 1) < 0 && html.indexOf(b, j + 1) < 0, file + '：書きこむ場所「' + key + '」が見つかりません（ページを build.py で作り直したら直ります）');
  need(!/undefined|NaN|null|Infinity/.test(content), file + '：「' + key + '」の中身がおかしい：' + content.slice(0, 80));
  return html.slice(0, i + a.length) + content + html.slice(j);
}
function fillLd(html, file, fn) {
  const re = /(<script type="application\/ld\+json">)([\s\S]*?)(<\/script>)/, m = html.match(re);
  need(m, file + '：構造化データが見つかりません');
  const o = JSON.parse(m[2]); fn(o['@graph']);
  return html.replace(re, () => m[1] + JSON.stringify(o).replace(/<\//g, '<\\/') + m[3]);
}

/* 1時間に1回の起動のとき、いま書かなくてよいなら、その理由を返す */
function skip(today, total) {
  if (iso(nowMs).slice(11, 16) < READY) return 'まだ朝5時10分より前なので、気象庁の5時の発表を待ちます。';
  try {
    const d = JSON.parse(read(path.join(BF, 'data', JSN))), from = Date.parse(today + 'T05:00:00+09:00');
    if (d.date === today && d.prefectures.length === total && d.prefectures.every(p => Date.parse(p.issued) >= from)) return 'きょう（' + today + '）の分は、もう書けています（気象庁 ' + V.issuedStr(d.issued) + '発表）。';
  } catch (e) { /* 読めないときは、書き直す */ }
  return null;
}

async function main() {
  const hub = read(path.join(BF, 'index.html')), mp = hub.match(/data-params="\/beer-forecast\/data\/(params-[0-9a-f]+\.json)"/), ma = hub.match(/src="\/beer-forecast\/(app-[0-9a-f]+\.js)"/);
  need(mp, '全国ページに、係数ファイルの名前がありません');
  const P = JSON.parse(read(path.join(BF, 'data', mp[1]))); C.init(P);
  if (!ma || !read(path.join(BF, ma[1])).includes(read(path.join(__dirname, 'src/core.js')))) console.warn('注意：公開中の画面の計算と、道具の core.js がちがいます。ページを作り直して、いっしょに上げてください。');

  const now = C.jstNow(nowMs), today = now.key, keys = []; for (let i = 0; i < 8; i++) keys.push(C.addDays(today, i));
  const why = opt.hourly && skip(today, P.prefs.length);
  if (why) { console.log(why); return; }

  /* 1) 47都道府県の予報を読む */
  const got = [], missing = [];
  for (const pr of P.prefs) {
    let f = null, o = null;
    try { f = await forecastOf(pr); } catch (e) { console.warn(pr.name + '：' + e.message); }
    if (f && !(f.days[today] && f.days[today].tmax != null) && now.hour >= 12) { try { o = await observedOf(pr, today); } catch (e) { console.warn(pr.name + '：実況を読めませんでした'); } }
    const rows = keys.map(k => [k, C.calc('beer', pr.slug, k, C.dayOf(pr.slug, k, f && f.days[k], o, null))]);
    if (rows[1][1].d.src === 'normal' || (rows[0][1].d.src === 'normal' && now.hour < 17)) missing.push(pr.name);
    got.push({ pr, f, rows });
    if (!opt.from) await sleep(120);
  }
  need(missing.length <= MAX_MISSING, '予報を読めない県が多すぎます（' + missing.length + '：' + missing.join('、') + '）。書きかえずに終わります');

  /* 2) おかしな値がないか */
  for (const g of got) for (const [k, b] of g.rows) {
    const d = b.d, w = g.pr.name + ' ' + k;
    need(isFinite(b.index) && b.index > 15 && b.index < 600, w + '：指数が範囲の外（' + b.index + '）');
    need(d.T == null || (d.T > -45 && d.T < 48), w + '：気温が範囲の外（' + d.T + '）');
    need(d.pop == null || (d.pop >= 0 && d.pop <= 1), w + '：降水確率が範囲の外（' + d.pop + '）');
    need(!d.code || C.wxKind(d.code).text !== '—', w + '：知らない天気の番号（' + d.code + '）');
  }
  const cnt = {}; got.forEach(g => { if (g.f) cnt[g.f.issued] = (cnt[g.f.issued] || 0) + 1; });
  const issued = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0];
  const outs = keys.map(k => [k, C.calc('out', HUB_PREF, k, C.dayOf(HUB_PREF, k, null, null, null))]);

  /* 3) データファイル */
  const data = {
    name: 'クラフトビール予報 — 47都道府県のクラフトビール指数（毎朝更新）', url: ROOT + '#today', date: today, generated: iso(nowMs), issued: issued,
    about: '指数は、その都道府県の平年の平均的な日を100とした、ビールの出方の目安。prefectures[].days[].index は「家で飲む」（ビールの購入）、out[].index は「お店で飲む」（外食の飲酒代。天気との関係がはっきりしなかったため全国共通）。',
    fields: { issued: '気象庁が予報を発表した時刻', index: 'クラフトビール指数（家で飲む）', level: '75未満＝静かな日、75〜94＝ふだんの日、95〜119＝やや出る日、120〜159＝よく出る日、160以上＝とても出る日', weather: '気象庁の予報の天気', tmax: '最高気温（℃）', tmin: '最低気温（℃）', tmax_normal: '観測地点（point）の平年の最高気温（℃、1991〜2020年）', temp_point: '気温の地点が point とちがうときだけ、その地点', pop: '降水確率（%）', source: 'forecast＝気象庁の予報、observed＝アメダスの実況、normal＝平年値' },
    out: outs.slice(0, V.DAYS).map(([k, b]) => ({ date: k, index: V.r0(b.index), level: V.LV[b.lv] })),
    prefectures: got.map(g => ({
      code: g.pr.jis, name: g.pr.name, slug: g.pr.slug, point: g.pr.cap, url: ROOT + g.pr.slug + '/', issued: g.f ? g.f.issued : null,
      days: g.rows.slice(0, V.DAYS).map(([k, b]) => {
        const d = b.d, x = { date: k, index: V.r0(b.index), level: V.LV[b.lv], weather: d.code ? C.wxKind(d.code).text : null, weather_code: d.code, tmax: d.show, tmin: d.tmin == null ? null : d.tmin, tmax_normal: d.tn, pop: d.pop == null ? null : Math.round(d.pop * 100), source: d.src };
        if (d.pt) x.temp_point = d.pt;
        return x;
      })
    })),
    credit: '出典：気象庁ホームページ（府県天気予報・週間天気予報・平年値）、総務省統計局「家計調査」をもとに HIROSHIMA NOH BREWERY（株式会社なちゅbio）が計算。指数は目安であり、実際の販売数量を約束するものではありません。'
  };
  const jf = path.join(BF, 'data', JSN);
  if (fs.existsSync(jf)) {                       // 中身が同じなら、作った時刻も前のまま（むだな書きかえをしない）
    try { const old = JSON.parse(read(jf)), g = old.generated; if (JSON.stringify({ ...old, generated: 0 }) === JSON.stringify({ ...data, generated: 0 })) data.generated = g; } catch (e) { /* こわれていたら作り直す */ }
  }
  const q = s => /[",\r\n]/.test(String(s)) ? '"' + String(s).replace(/"/g, '""') + '"' : s == null ? '' : String(s);
  const csv = [['日付', '曜日', '都道府県コード', '都道府県', '観測地点', 'クラフトビール指数（家で飲む）', '段階', '指数（お店で飲む・全国共通）', '天気', '最高気温（℃）', '気温の地点', '平年の最高気温（℃）', '降水確率（%）', '計算のもと', '予報の発表']];
  const srcJa = { forecast: '気象庁の予報', observed: 'アメダスの実況', normal: '平年値' };
  for (let i = 0; i < V.DAYS; i++) for (const p of data.prefectures) {
    const x = p.days[i];
    csv.push([x.date, V.WD[C.wd(x.date)] + (C.isHol(x.date) ? '・祝' : ''), p.code, p.name, p.point, x.index, x.level, data.out[i].index, x.weather, x.tmax, x.tmax == null ? '' : x.temp_point || p.point, x.tmax_normal, x.pop, srcJa[x.source], x.source === 'normal' ? '' : p.issued]);
  }
  const out = {};
  out[jf] = JSON.stringify(data);
  out[path.join(BF, 'data', CSV)] = '\ufeff' + csv.map(r => r.map(q).join(',')).join('\r\n') + '\r\n\r\n' + q(data.credit + ' ' + ROOT) + '\r\n';

  /* 4) ページ */
  const updTag = '<time datetime="' + today + '">' + (+today.slice(0, 4)) + '年' + V.fmtDate(today, false) + '</time>';
  function page(html, file, g, extra) {
    const b = g.rows[0][1], d = b.d, scale = V.weekScale(g.rows), put = (k, c) => { html = fill(html, k, c, file); };
    put('date', V.fmtDate(today)); put('place', V.pname(g.pr)); put('idx', String(V.r0(b.index)));
    put('level', '<span id="bf-level" class="lv l' + b.lv + '">' + V.LV[b.lv] + '</span>');
    put('say', V.sayText(b.index, 'beer')); put('wx', V.wxHTML(d, now.hour >= 17)); put('parts', V.partsHTML(b, 'beer'));
    put('status', V.statusText(g.pr, d, g.f && g.f.issued, 'beer'));
    put('sum', V.esc(V.summary(g.pr, g.rows.slice(0, V.DAYS), outs[0][1], now.hour >= 17)));
    put('week', g.rows.map(([k, x], i) => '<li><div class="wk' + (i === 0 ? ' on' : '') + '">' + V.weekInner(k, x, false, scale).replace('<span class="wk-v"><b>', '<span class="wk-v"><b><span class="vh">指数 </span>') + '</div></li>').join(''));
    put('upd', updTag);
    if (extra) extra(put);
    return fillLd(html, file, graph => graph.forEach(n => {
      if (n['@type'] === 'WebPage') n.dateModified = data.generated;
      if (n['@id'] === ROOT + '#dataset-today') { n.dateModified = data.generated; n.temporalCoverage = today + '/' + keys[V.DAYS - 1]; }
    }));
  }
  const list = got.map(g => [g.pr, g.rows.slice(0, V.DAYS)]);
  const nation = V.nation(list, outs[0][1]);
  out[path.join(BF, 'index.html')] = page(hub, 'beer-forecast/index.html', got.find(g => g.pr.slug === HUB_PREF), put => {
    put('nation', V.esc(nation)); put('t47', V.tableHTML(list, issued));
  });
  for (const g of got) {
    const f = path.join(BF, g.pr.slug, 'index.html');
    out[f] = page(read(f), 'beer-forecast/' + g.pr.slug + '/index.html', g);
  }

  /* 5) サイトマップの日付（予報の48ページだけ） */
  const sf = path.join(PUB, 'sitemap-home.xml');
  let n = 0;
  out[sf] = read(sf).replace(/(<url><loc>https:\/\/hiroshima-noh-brewery\.com\/beer-forecast\/[^<]*<\/loc><lastmod>)[0-9-]+(<\/lastmod>)/g, (m, a, b) => { n++; return a + today + b; });
  need(n === P.prefs.length + 1, 'サイトマップの予報ページの数が合いません（' + n + '）');

  /* 6) ここまで全部できたら、変わったファイルだけを書く */
  let changed = 0;
  for (const f of Object.keys(out)) if (!fs.existsSync(f) || read(f) !== out[f]) { fs.writeFileSync(f, out[f]); changed++; }
  const line = '予報の書き出し ' + today + '（気象庁 ' + V.issuedStr(issued) + '発表' + (missing.length ? '、' + missing.join('・') + 'は平年値' : '') + '）';
  if (opt.msg) fs.writeFileSync(opt.msg, line + '\n');
  console.log(line + '\n' + nation + '\n書きかえたファイル：' + changed);
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, '### ' + line + '\n\n' + nation + '\n\n書きかえたファイル：' + changed + '\n');
}
main().catch(e => { console.error('書き出しをやめました：' + (e.message || e)); process.exit(1); });
