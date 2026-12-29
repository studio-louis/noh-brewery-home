/* 毎朝の書き出し（daily.js）のテスト。気象庁にはつながず、保存した予報（fixtures/jmafc、2026-12-28 の夕方の発表）を使う。
   使い方: node test/test_daily.js <public_html のフォルダー> */
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const src = path.resolve(process.argv[2] || path.join(__dirname, '../../../../public_html')), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'bf-')), fx = path.join(__dirname, 'fixtures/jmafc');
const pub = path.join(tmp, 'pub'); fs.mkdirSync(pub); fs.cpSync(path.join(src, 'beer-forecast'), path.join(pub, 'beer-forecast'), { recursive: true }); fs.copyFileSync(path.join(src, 'sitemap-home.xml'), path.join(pub, 'sitemap-home.xml'));
const run = (...a) => spawnSync('node', [path.join(__dirname, '../daily.js'), pub, ...a], { encoding: 'utf8' });
const snap = () => { const o = {}; (function w(d) { for (const x of fs.readdirSync(d)) { const f = path.join(d, x); fs.statSync(f).isDirectory() ? w(f) : o[f] = fs.readFileSync(f).toString('base64').length + ':' + require('crypto').createHash('sha256').update(fs.readFileSync(f)).digest('hex'); } })(pub); return JSON.stringify(o); };
let ng = 0; const ok = (c, m) => { console.log((c ? 'OK  ' : 'NG  ') + m); if (!c) ng++; };
const T = ['--from', fx, '--now', '2026-12-28T20:40:00+09:00'];
let r = run(...T); ok(r.status === 0, '書き出せる：' + r.stdout.split('\n')[0]);
const j = JSON.parse(fs.readFileSync(path.join(pub, 'beer-forecast/data/craft-beer-index-today.json'), 'utf8'));
ok(j.date === '2026-12-28' && j.prefectures.length === 47 && j.prefectures.every(p => p.days.length === 7), '47都道府県×7日');
const h = fs.readFileSync(path.join(pub, 'beer-forecast/hiroshima/index.html'), 'utf8'), hi = j.prefectures.find(p => p.slug === 'hiroshima');
ok(h.includes('<!--d:idx-->' + hi.days[0].index + '<!--/d:idx-->') && /"dateModified":"2026-12-28T/.test(h), '県のページに、データファイルと同じ数字');
const a = snap(); r = run(...T); ok(r.status === 0 && snap() === a, '2回目は何も変わらない');
const few = path.join(tmp, 'few'); fs.cpSync(fx, few, { recursive: true }); ['130000', '270000', '340000'].forEach(x => fs.unlinkSync(path.join(few, x + '.json')));
r = run('--from', few, '--now', '2026-12-28T20:45:00+09:00'); ok(r.status === 1 && snap() === a, '3県の予報が読めないときは、書きかえずに止まる');
r = run('--from', fx, '--now', '2026-12-30T09:00:00+09:00'); ok(r.status === 1 && snap() === a, '古い発表では、書きかえずに止まる');
fs.rmSync(tmp, { recursive: true }); process.exit(ng ? 1 : 0);
