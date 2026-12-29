/* クラフトビール予報 — 計算の部品（ページとテストの両方で使う）
   指数 = 100 × exp( 季節の基準線 + 暦の効果 + 気温の効果 + 雨の効果 − その県の平年の年平均 )
   係数は params.json にあり、Python の参照実装（tools/beer-forecast/engine.py）と同じ結果になる。 */
var BFCore = (function () {
  'use strict';
  var P = null, HOL = null, BYSLUG = {};
  var MSTART = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
  var DAY = 86400000, JST = 9 * 3600000;

  function init(params) {
    P = params; HOL = {}; BYSLUG = {};
    for (var i = 0; i < P.holidays.length; i++) HOL[P.holidays[i]] = 1;
    for (var j = 0; j < P.prefs.length; j++) BYSLUG[P.prefs[j].slug] = P.prefs[j];
  }
  function pref(slug) { return BYSLUG[slug] || null; }

  /* ---- 日付（すべて日本時間のカレンダー日で扱う。key は 'YYYY-MM-DD'） ---- */
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function keyOf(y, m, d) { return y + '-' + p2(m) + '-' + p2(d); }
  function parts(key) { return { y: +key.slice(0, 4), m: +key.slice(5, 7), d: +key.slice(8, 10) }; }
  function utcOf(key) { var q = parts(key); return Date.UTC(q.y, q.m - 1, q.d); }
  function addDays(key, n) { var t = new Date(utcOf(key) + n * DAY); return keyOf(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate()); }
  function wd(key) { return (new Date(utcOf(key)).getUTCDay() + 6) % 7; }           /* 月=0 … 日=6 */
  function jstNow(ms) {
    var t = new Date((ms == null ? Date.now() : ms) + JST);
    return { key: keyOf(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate()), hour: t.getUTCHours(), min: t.getUTCMinutes() };
  }
  function isHol(key) { return HOL[key] === 1; }
  function thirdSundayJune(y) {
    var first = new Date(Date.UTC(y, 5, 1)).getUTCDay();                               /* 0=日 */
    return keyOf(y, 6, 1 + ((7 - first) % 7) + 14);
  }

  /* ---- 季節の基準線：1年を36の「旬」に分けた値を、直線でつなぐ ---- */
  function pos(m, d) { return (m === 2 && d === 29) ? 59.0 : MSTART[m - 1] + d - 0.5; }
  function base(kind, key) {
    var q = parts(key), kn = P.knots, hv = P[kind].base, p = pos(q.m, q.d), n = kn.length, a, b, va, vb, j;
    if (p < kn[0]) { a = kn[n - 1] - 365; b = kn[0]; va = hv[n - 1]; vb = hv[0]; }
    else if (p >= kn[n - 1]) { a = kn[n - 1]; b = kn[0] + 365; va = hv[n - 1]; vb = hv[0]; }
    else { j = 0; while (j + 1 < n && kn[j + 1] <= p) j++; a = kn[j]; b = kn[j + 1]; va = hv[j]; vb = hv[j + 1]; }
    var w = (p - a) / (b - a);
    return va * (1 - w) + vb * w;
  }

  /* ---- 暦の効果：曜日、祝日、祝前日、3連休、年末年始・お盆・大型連休、父の日、月の中の日にち ---- */
  function cal(kind, key) {
    var k = P[kind], q = parts(key), w = wd(key), e = k.dow[w], h = isHol(key), mmdd = q.m * 100 + q.d, g, r, ing = false;
    if (h && w < 5) e += k.hol_wd;
    if (!h && w < 4 && isHol(addDays(key, 1))) e += k.prehol;
    if (k.special[mmdd] != null) e += k.special[mmdd];
    var f = thirdSundayJune(q.y);
    if (key === f) e += k.fathers_sun; else if (key === addDays(f, -1)) e += k.fathers_sat;
    for (g in P.groups) {
      r = P.groups[g];
      if (mmdd >= r[0] && mmdd <= r[1]) { ing = true; if (w >= 5) e += k.group[g][0]; else if (w === 4) e += k.group[g][1]; }
    }
    /* 3連休（月曜が祝日）の金・土・日。行事の期間は、日付ごとの効果に入っているので足さない */
    if (w >= 4 && !ing && !(w === 4 && h) && isHol(addDays(key, 7 - w))) e += k.ren[w - 4];
    return e + k.dom[q.d - 1];
  }

  /* ---- 気温と雨の効果 ---- */
  function fT(kind, T) { var k = P[kind]; return k.bT * T + k.bT26 * Math.max(0, T - P.knotT); }
  function normalTx(pr, key) { var q = parts(key); return pr.tx[q.m - 1][q.d - 1]; }
  function normalRain(pr, key) { return pr.rain[parts(key).m - 1]; }
  function natTx(key) { var q = parts(key); return P.tnat[q.m - 1][q.d - 1]; }

  /* 週間予報の気温の地点が県庁所在地とちがう県（埼玉・千葉・山口）で、計算に使う最高気温：
     その地点の「予報と平年値の差」を、県庁所在地の平年値に足す */
  function capT(pr, key, v) { var q = parts(key); return Math.round((normalTx(pr, key) + (v - pr.wk.tx[q.m - 1][q.d - 1])) * 10) / 10; }

  /* T, rain を省くと、その県の平年値を使う。kind='out'（お店で飲む）は天気を使わない。 */
  function breakdown(kind, slug, key, T, rain) {
    var pr = BYSLUG[slug], k = P[kind], q = parts(key);
    var tn = normalTx(pr, key), rn = normalRain(pr, key);
    var useT = (T == null) ? tn : T, useR = (rain == null) ? rn : rain;
    var b = base(kind, key), c = cal(kind, key);
    var clim = fT(kind, tn) - fT(kind, natTx(key)) + k.rho * (rn - P.rnat[q.m - 1]);   /* 平年の気候の分 */
    var temp = fT(kind, useT) - fT(kind, tn);                                           /* 平年との差の分 */
    var rainE = k.rho * (useR - rn);
    var norm = (kind === 'beer') ? pr.norm : k.norm;
    var total = b + c + clim + temp + rainE - norm;
    return {
      index: 100 * Math.exp(total),
      season: Math.exp(b + clim - norm + k.calmean), calendar: Math.exp(c - k.calmean),
      temp: Math.exp(temp), rain: Math.exp(rainE), tn: tn, rn: rn, T: useT, pop: useR
    };
  }
  function index(kind, slug, key, T, rain) { return breakdown(kind, slug, key, T, rain).index; }

  var LEVELS = [75, 95, 120, 160];
  function level(v) { var i = 0; while (i < 4 && v >= LEVELS[i]) i++; return i + 1; }     /* 1..5 */

  /* ---- 気象庁の予報 JSON を、日付ごとの {code,pop,tmax,tmin} にまとめる ---- */
  function num(s) { if (s == null || s === '') return null; var v = Number(s); return isFinite(v) ? v : null; }
  function areaByName(areas, name) { for (var i = 0; i < areas.length; i++) if (areas[i].area && areas[i].area.name === name) return areas[i]; return null; }
  function parseForecast(slug, json, nowMs) {
    var pr = BYSLUG[slug], days = {}, i, a, td, key, hr, v, today = jstNow(nowMs).key;
    function slot(k) { return days[k] || (days[k] = { code: null, pop: null, tmax: null, tmin: null, est: false, pt: null, raw: null }); }
    if (!json || !json.length) return null;
    var S = json[0], W = json[1], issued = (S && S.reportDatetime) || null;
    /* 週間予報（先に入れて、あとで短期予報で上書きする） */
    if (W && W.timeSeries && W.timeSeries[0]) {
      td = W.timeSeries[0].timeDefines; a = W.timeSeries[0].areas[0];
      for (i = 0; i < td.length; i++) {
        key = td[i].slice(0, 10);
        if (a.weatherCodes && a.weatherCodes[i]) slot(key).code = String(a.weatherCodes[i]);
        v = num(a.pops && a.pops[i]); if (v != null) slot(key).pop = v / 100;
      }
      if (W.timeSeries[1]) {
        td = W.timeSeries[1].timeDefines;
        var cap = areaByName(W.timeSeries[1].areas, pr.cap), wk = (!cap && pr.wk) ? areaByName(W.timeSeries[1].areas, pr.wk.name) : null;
        for (i = 0; i < td.length; i++) {
          key = td[i].slice(0, 10);
          if (cap) {
            v = num(cap.tempsMax[i]); if (v != null) slot(key).tmax = v;
            v = num(cap.tempsMin[i]); if (v != null) slot(key).tmin = v;
          } else if (wk) {
            /* 県庁所在地が週間予報の気温地点でない県：画面には気象庁の値（その地点の気温）をそのまま出し、計算には capT() の値を使う */
            v = num(wk.tempsMax[i]);
            if (v != null) { var sl = slot(key); sl.tmax = capT(pr, key, v); sl.est = true; sl.pt = pr.wk.name; sl.raw = v; sl.tmin = num(wk.tempsMin[i]); }
          }
        }
      }
    }
    /* 短期予報：天気 */
    if (S && S.timeSeries) {
      var ts = S.timeSeries;
      if (ts[0] && ts[0].areas) {
        td = ts[0].timeDefines; a = ts[0].areas[pr.wa] || ts[0].areas[0];
        for (i = 0; i < td.length; i++) { key = td[i].slice(0, 10); if (a.weatherCodes && a.weatherCodes[i]) slot(key).code = String(a.weatherCodes[i]); }
      }
      /* 降水確率（6時間ごと）→ その日の残りの時間帯の最大 */
      if (ts[1] && ts[1].areas) {
        td = ts[1].timeDefines; a = ts[1].areas[pr.wa] || ts[1].areas[0]; var mx = {};
        for (i = 0; i < td.length; i++) { key = td[i].slice(0, 10); v = num(a.pops && a.pops[i]); if (v != null) mx[key] = Math.max(mx[key] == null ? 0 : mx[key], v); }
        for (key in mx) slot(key).pop = mx[key] / 100;
      }
      /* 気温（0時＝朝の最低、9時＝日中の最高） */
      if (ts[2] && ts[2].areas) {
        td = ts[2].timeDefines; a = areaByName(ts[2].areas, pr.cap);
        if (a) {
          var seen = {};
          for (i = 0; i < td.length; i++) {
            key = td[i].slice(0, 10); hr = +td[i].slice(11, 13); v = num(a.temps[i]); if (v == null) continue;
            seen[key] = seen[key] || {};
            if (hr === 9) seen[key].max = v; else if (hr === 0) seen[key].min = v;
          }
          for (key in seen) {
            if (seen[key].max != null) { var sm = slot(key); if (sm.est) sm.tmin = null; sm.tmax = seen[key].max; sm.est = false; sm.pt = null; sm.raw = null; }
            /* 当日の「最低」は、発表の時刻によって最高と同じ値が入ることがあるので、そのときは使わない */
            if (seen[key].min != null && !(key === today && seen[key].min === seen[key].max)) slot(key).tmin = seen[key].min;
          }
        }
      }
    }
    return { issued: issued, days: days };
  }
  /* 天気コード → 絵の種類と、雨（雪）の見込み（降水確率がない日の代わり） */
  function wxKind(code) {
    var t = P.telops[code], main = code ? code.charAt(0) : '', grp = t ? t[1] : '', txt = t ? t[0] : '';
    var wet = (grp === '300') ? 'rain' : (grp === '400') ? 'snow' : null, icon;
    if (main === '3') icon = 'rain'; else if (main === '4') icon = 'snow';
    else if (main === '1') icon = wet ? (wet === 'rain' ? 'sunrain' : 'sunsnow') : (txt.indexOf('曇') >= 0 ? 'suncloud' : 'sun');
    else if (main === '2') icon = wet ? (wet === 'rain' ? 'cloudrain' : 'cloudsnow') : (txt.indexOf('晴') >= 0 ? 'suncloud' : 'cloud');
    else icon = 'cloud';
    var popGuess = (main === '3' || main === '4') ? 0.8 : wet ? 0.5 : 0.1;
    return { icon: icon, text: txt || '—', popGuess: popGuess };
  }

  /* その日の天気を決める。最新の予報 → きょうの実況 → 毎朝の書き出し（seed） → 平年値 の順に、あるものを使う。
     T＝計算に使う最高気温、show＝画面に出す最高気温（気象庁の値そのまま）、pt＝その地点（県庁所在地でないとき） */
  function dayOf(slug, key, live, obs, seed) {
    var out = { T: null, show: null, pt: null, pop: null, code: null, tmin: null, src: 'normal', est: false, tn: normalTx(BYSLUG[slug], key) };
    function setT(d, src) { out.T = d.tmax; out.show = d.raw != null ? d.raw : d.tmax; out.pt = d.pt || null; out.est = !!d.est; out.src = src; if (out.tmin == null) out.tmin = d.tmin; }
    function setPop(d) { if (d.pop != null) out.pop = d.pop; else if (d.code) out.pop = wxKind(d.code).popGuess; }
    if (live) { out.code = live.code; out.tmin = live.tmin; if (live.tmax != null) setT(live, 'forecast'); setPop(live); }
    if (out.T == null && obs && obs.key === key && obs.tmax != null) setT(obs, 'observed');
    if (seed) { if (out.code == null) out.code = seed.code; if (out.T == null && seed.tmax != null) setT(seed, 'seed'); if (out.pop == null) setPop(seed); }
    return out;
  }
  function calc(kind, slug, key, d) {
    var b = breakdown(kind, slug, key, kind === 'beer' ? d.T : null, kind === 'beer' ? d.pop : null);
    b.d = d; b.lv = level(b.index); return b;
  }
  /* 毎朝の書き出し（craft-beer-index-today.json）の1県ぶんを、parseForecast と同じ形にもどす */
  function seedOf(o) {
    var pr = BYSLUG[o.slug], days = {}; if (!pr) return null;
    o.days.forEach(function (x) {
      if (x.source === 'normal') return;
      var far = x.temp_point && x.temp_point !== pr.cap && pr.wk;
      days[x.date] = { code: x.weather_code, pop: x.pop == null ? null : x.pop / 100, tmax: x.tmax == null ? null : far ? capT(pr, x.date, x.tmax) : x.tmax, tmin: x.tmin, est: !!far, pt: far ? x.temp_point : null, raw: far ? x.tmax : null };
    });
    return { issued: o.issued, days: days };
  }

  return {
    init: init, pref: pref, keyOf: keyOf, parts: parts, addDays: addDays, wd: wd, jstNow: jstNow, isHol: isHol,
    base: base, cal: cal, fT: fT, normalTx: normalTx, normalRain: normalRain, breakdown: breakdown, index: index,
    level: level, LEVELS: LEVELS, parseForecast: parseForecast, wxKind: wxKind, thirdSundayJune: thirdSundayJune, capT: capT, dayOf: dayOf, calc: calc, seedOf: seedOf
  };
})();
if (typeof module !== 'undefined' && module.exports) module.exports = BFCore;

/* クラフトビール予報 — 文と表の部品。
   ページの画面（app.js）と、毎朝の書き出し（daily.js）の両方が、同じ言い方・同じ表になるように、ここを使う。 */
var BFView = (function () {
  'use strict';
  var C = (typeof BFCore !== 'undefined') ? BFCore : require('./core.js');
  var WD = ['月', '火', '水', '木', '金', '土', '日'];
  var LV = ['', '静かな日', 'ふだんの日', 'やや出る日', 'よく出る日', 'とても出る日'];
  var DAYS = 7;                                                                        /* 「1週間」＝きょうをふくむ7日 */

  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function r0(v) { return Math.round(v); }
  function fmtDate(key, long) { var q = C.parts(key); return q.m + '月' + q.d + '日' + (long === false ? '' : '（' + WD[C.wd(key)] + '）'); }
  function pct(x) { var p = Math.round((x - 1) * 100); return p === 0 ? '±0%' : (p > 0 ? '+' : '−') + Math.abs(p) + '%'; }
  function tempStr(v) { return (v == null) ? '—' : (Math.round(v * 10) / 10).toString().replace('-', '−') + '℃'; }
  function icon(name) { return '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-' + name + '"/></svg>'; }
  /* 発表の時刻：'2026-12-29T05:00:00+09:00' → 12月29日5時 */
  function issuedStr(iso) { var mi = +iso.slice(14, 16); return (+iso.slice(5, 7)) + '月' + (+iso.slice(8, 10)) + '日' + (+iso.slice(11, 13)) + '時' + (mi ? mi + '分' : ''); }
  function pname(pr) { return pr.name + '（' + pr.cap + '）'; }
  function pt(d) { return d.pt ? '（' + d.pt + '）' : ''; }                                 /* 気温の地点が県庁所在地でないときだけ */
  function diffStr(d) { var df = Math.round((d.T - d.tn) * 10) / 10; return '平年' + (df === 0 ? '並み' : (df > 0 ? 'より+' : 'より−') + Math.abs(df).toFixed(1) + '℃'); }

  /* ---- カード ---- */
  function sayText(v, mode) {
    var x = v / 100, t;
    if (v >= 110) t = 'ふだんの日の約' + (Math.round(x * 10) / 10) + '倍';
    else if (v <= 90) t = 'ふだんの日より約' + Math.round(100 - v) + '%少なめ';
    else t = 'ふだんの日とほぼ同じ';
    return t + (mode === 'beer' ? '、ビールが買われる見込みです。' : '、お店でお酒が飲まれる見込みです。');
  }
  function wxHTML(d, night) {
    var wx = d.code ? C.wxKind(d.code) : null, tl = [];
    if (d.T != null) {
      tl.push((d.src === 'observed' ? 'きょうの最高（実況）' : '最高') + ' ' + tempStr(d.show) + pt(d));
      if (d.tmin != null) tl.push('最低 ' + tempStr(d.tmin) + pt(d));
      tl.push(diffStr(d));
    } else tl.push('平年の最高 ' + tempStr(d.tn));
    if (d.pop != null && d.code) tl.push('降水確率 ' + Math.round(d.pop * 100) + '%');
    return (wx ? icon(wx.icon) + '<span class="wx-t">' + esc(wx.text) + (night ? '（今夜）' : '') + '</span>' : '<span class="wx-t">平年の天気で計算</span>') +
      '<span class="wx-n">' + esc(tl.join('　')) + '</span>';
  }
  function partsHTML(b, mode) {
    var items = [['季節', b.season], ['曜日・行事', b.calendar]];
    if (mode === 'beer') { items.push(['気温', b.temp]); items.push(['雨', b.rain]); }
    return items.map(function (it) { return '<div><dt>' + it[0] + '</dt><dd>' + pct(it[1]) + '</dd></div>'; }).join('');
  }
  /* 何をもとに計算したか。issued＝使った予報の発表時刻 */
  function statusText(pr, d, issued, mode) {
    if (mode === 'out') return '「お店で飲む」指数は、曜日・行事・季節だけで計算しています（全国共通）。';
    if (d.src === 'observed') return '気温は気象庁アメダス（' + pr.cap + '）のきょうの実況、天気は予報で計算。';
    if ((d.src === 'forecast' || d.src === 'seed') && issued) return '気象庁 ' + issuedStr(issued) + '発表の予報（' + (d.pt || pr.cap) + '）で計算。';
    if (d.code) return '気温は平年値、天気は気象庁の予報で計算。';
    return '予報の範囲の外です。平年値（1991〜2020年）で計算しています。';
  }

  /* ---- 1週間（1日ぶんの中身） ---- */
  function weekInner(k, b, isToday, scale) {
    var d = b.d, wx = d.code ? C.wxKind(d.code) : null, w = C.wd(k), hol = C.isHol(k), q = C.parts(k);
    return '<span class="wk-d' + (w === 6 || hol ? ' sun' : w === 5 ? ' sat' : '') + '"><b>' + q.m + '/' + q.d + '</b><small>' + (isToday ? 'きょう ' : '') + WD[w] + (hol ? '・祝' : '') + '</small></span>' +
      '<span class="wk-w">' + (wx ? icon(wx.icon) : '') + '<small>' + (wx ? esc(wx.text) : '平年値') + '</small></span>' +
      '<span class="wk-t">' + (d.T != null ? tempStr(d.show) + (d.tmin != null ? ' / ' + tempStr(d.tmin) : '') + pt(d) : '平年 ' + tempStr(d.tn)) + '</span>' +
      '<span class="wk-bar"><i class="l' + b.lv + '" style="--v:' + Math.min(100, b.index / scale * 100).toFixed(1) + '%"></i></span>' +
      '<span class="wk-v"><b>' + r0(b.index) + '</b><small>' + LV[b.lv] + '</small></span>';
  }
  function weekScale(rows) { var m = 0; rows.forEach(function (r) { m = Math.max(m, r[1].index); }); return Math.max(200, Math.ceil(m / 50) * 50); }

  /* ---- 文章でのまとめ（1県ぶん）。rows＝きょうからの [日付, 家で飲む] を7日ぶん、out＝きょうの「お店で飲む」 ---- */
  function edges(rows, val) { var hi = rows[0], lo = rows[0]; rows.forEach(function (r) { if (val(r) > val(hi)) hi = r; if (val(r) < val(lo)) lo = r; }); return [hi, lo]; }
  function summary(pr, rows, out, night) {
    var t = rows[0], b = t[1], d = b.d, w = [], v = function (r) { return r0(r[1].index); }, e = edges(rows, v);
    if (d.code) w.push(C.wxKind(d.code).text + (night ? '（今夜）' : ''));
    if (d.T != null) w.push('最高気温' + tempStr(d.show) + pt(d) + '（' + (d.src === 'observed' ? '実況、' : '') + diffStr(d) + '）');
    if (d.pop != null && d.code) w.push('降水確率' + Math.round(d.pop * 100) + '%');
    return pr.name + 'のクラフトビール指数は、これから1週間では' + fmtDate(e[0][0]) + 'の' + v(e[0]) + 'が山、' + fmtDate(e[1][0]) + 'の' + v(e[1]) + 'が谷。' +
      fmtDate(t[0]) + 'は' + r0(b.index) + '（' + LV[b.lv] + '）で、' + (d.T != null ? '天気は' + w.join('、') + 'です。' : '天気は平年値で計算しています。') +
      'お店で飲む指数は' + r0(out.index) + '（' + LV[out.lv] + '）です。';
  }

  /* ---- 47都道府県の1週間。list＝[[県, きょうからの7日ぶん], …] ---- */
  function nation(list, out) {
    var today = list[0][1][0][0], v = function (x) { return r0(x[1][0][1].index); }, e = edges(list, v), i, best = 0, mean = [];
    for (i = 0; i < list[0][1].length; i++) { mean[i] = list.reduce(function (a, x) { return a + x[1][i][1].index; }, 0) / list.length; if (mean[i] > mean[best]) best = i; }
    return fmtDate(today) + 'の「家で飲む」指数は、47都道府県の平均で' + r0(mean[0]) + '（' + LV[C.level(mean[0])] + '）。' +
      'いちばん高いのは' + e[0][0].name + 'の' + v(e[0]) + '、いちばん低いのは' + e[1][0].name + 'の' + v(e[1]) + 'です。' +
      '1週間の山は' + fmtDate(list[0][1][best][0]) + 'で、平均' + r0(mean[best]) + '。' +
      '「お店で飲む」指数は全国共通で、' + fmtDate(today) + 'は' + r0(out.index) + '（' + LV[out.lv] + '）です。';
  }
  function tableHTML(list, issued, note) {
    var days = list[0][1].map(function (r) { return r[0]; }), h = '', any = false, q0 = C.parts(days[0]);
    list.forEach(function (x) {
      var pr = x[0], d = x[1][0][1].d, wx = d.code ? C.wxKind(d.code) : null;
      h += '<tr><th scope="row"><a href="/beer-forecast/' + pr.slug + '/">' + pr.name + '</a></th>' +
        x[1].map(function (r) { var n = r[1].d.src === 'normal'; any = any || n; return '<td class="k l' + r[1].lv + (n ? ' nv' : '') + '">' + r0(r[1].index) + '</td>'; }).join('') +
        '<td class="tx">' + (wx ? esc(wx.text) : '—') + '</td><td>' + (d.T != null ? tempStr(d.show) + pt(d) : '—') + '</td><td>' + (d.T != null ? diffStr(d).replace(/^平年(より)?/, '') : '—') + '</td><td>' + (d.pop != null && d.code ? Math.round(d.pop * 100) + '%' : '—') + '</td></tr>';
    });
    return '<caption>' + q0.y + '年' + fmtDate(days[0]) + 'からの1週間の、47都道府県のクラフトビール指数（家で飲む。その県の平年の平均的な日＝100）。' + (issued ? '気象庁が' + issuedStr(issued) + 'に発表した予報で計算。' : '') + (note || '') + '右の4列は、' + fmtDate(days[0]) + 'の天気。' + (any ? 'うすい数字は、予報がないため平年値で計算した日。' : '') + '</caption>' +
      '<thead><tr><th scope="col">都道府県</th>' + days.map(function (k) { var q = C.parts(k), w = C.wd(k), hol = C.isHol(k); return '<th scope="col" class="dy' + (w === 6 || hol ? ' sun' : w === 5 ? ' sat' : '') + '"><time datetime="' + k + '">' + q.m + '/' + q.d + '</time><small>' + WD[w] + (hol ? '・祝' : '') + '</small></th>'; }).join('') +
      '<th scope="col" class="tx">天気</th><th scope="col">最高気温</th><th scope="col">平年との差</th><th scope="col">降水確率</th></tr></thead><tbody>' + h + '</tbody>';
  }

  return {
    WD: WD, LV: LV, DAYS: DAYS, esc: esc, r0: r0, fmtDate: fmtDate, pct: pct, tempStr: tempStr, icon: icon, issuedStr: issuedStr, pname: pname, pt: pt, diffStr: diffStr,
    sayText: sayText, wxHTML: wxHTML, partsHTML: partsHTML, statusText: statusText, weekInner: weekInner, weekScale: weekScale, summary: summary, nation: nation, tableHTML: tableHTML
  };
})();
if (typeof module !== 'undefined' && module.exports) module.exports = BFView;

/* クラフトビール予報 — 画面の動き。計算は BFCore（core.js）、文と表の形は BFView（view.js）にある。 */
(function () {
  'use strict';
  if (typeof document === 'undefined') return;
  var C = BFCore, V = BFView, D = document, B = D.body;
  var $ = function (id) { return D.getElementById(id); };
  var WD = V.WD, LV = V.LV, r0 = V.r0, fmtDate = V.fmtDate, pname = V.pname, tempStr = V.tempStr, sayText = V.sayText;
  var JMA = 'https://www.jma.go.jp/bosai/';
  var BASE_URL = 'https://hiroshima-noh-brewery.com/beer-forecast/';
  var BEERS = {
    hassaku: ['HASSAKU SAISON', 'セゾン', '八朔の香りに、山椒の余韻。', '鶏の塩焼き、白身の刺身、タイ料理', 'hassaku-saison', '147320402', 'b-hassaku'],
    gold: ['Mochimugi GOLD', 'ゴールデンエール', 'いつものビールに近い、飽きない味。', '天ぷら、焼き鳥（塩）、おでん', 'mochimugi-gold', '147321425', 'b-gold'],
    cha: ['CHA IPA', 'セッションIPA', 'お茶の香ばしさとホップ。後味は軽い。', '唐揚げ、餃子、だし巻き卵', 'cha-ipa', '133490396', 'b-cha'],
    hazy: ['Hazy Pione', 'ヘイジーエール', 'ぶどうが香る、やわらかな濁り。', '生ハム、モッツァレラ、エスニック', 'hazy-pione', '147331583', 'b-hazy'],
    pione: ['Pione Ale', 'アンバーエール', 'ワインのようなコク。苦みは控えめ。', '生ハム、カマンベール、鴨、豚の角煮', 'pione-ale', '147321001', 'b-pione'],
    stout: ['Caramel Honey Stout', 'スタウト', '甘そうで、意外とドライな黒。', 'チョコ、焼き鳥（タレ）、熟成チーズ', 'caramel-honey-stout', '147330966', 'b-stout']
  };
  var S = { slug: null, mode: 'beer', day: null, today: null, hour: 0, fc: {}, obs: {}, seed: {}, mapDay: 0, calSel: null, P: null };
  var live = /(^|\.)hiroshima-noh-brewery\.com$/.test(location.hostname);

  /* ---------- 小さな道具 ---------- */
  function el(tag, cls, txt) { var e = D.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function load(k) { try { return localStorage.getItem('bf.' + k); } catch (e) { return null; } }
  function save(k, v) { try { localStorage.setItem('bf.' + k, v); } catch (e) { } }
  function ev(name, params) { try { if (live && window.gtag) gtag('event', name, params || {}); } catch (e) { } }
  function prefUrl(slug) { return BASE_URL + slug + '/'; }
  function dl(name, mime, text) {
    var a = el('a'), url = URL.createObjectURL(new Blob([text], { type: mime }));
    a.href = url; a.download = name; D.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function toast(msg) { var t = $('bf-toast'); if (!t) return; t.textContent = msg; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(function () { t.hidden = true; }, 2600); }

  /* ---------- その日のデータ（最新の予報 → 実況 → 毎朝の書き出し → 平年値 の順に使う。決め方は core.js の dayOf） ---------- */
  function dayData(slug, key) {
    var f = S.fc[slug], sd = S.seed[slug];
    return C.dayOf(slug, key, f && f.data && f.data.days[key], S.obs[slug], sd && sd.days[key]);
  }
  function calc(slug, key, mode) { return C.calc(mode, slug, key, dayData(slug, key)); }
  function issuedOf(slug, d) { var f = S.fc[slug]; return d.src === 'seed' ? S.seed[slug].issued : f && f.data ? f.data.issued : null; }
  function weekRows(slug, mode, n) { var a = [], i, k; for (i = 0; i < n; i++) { k = C.addDays(S.today, i); a.push([k, calc(slug, k, mode)]); } return a; }

  /* ---------- 気象庁のデータを読む ---------- */
  function getJSON(url) { return fetch(url, { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  /* noObs=true のときは、きょうの実況（アメダス）までは読まない。地図が「あす」のあいだは要らないので、気象庁への読みこみを減らす */
  function loadForecast(slug, noObs) {
    var cur = S.fc[slug], pr = C.pref(slug);
    if (cur && (cur.loading || (cur.data && Date.now() - cur.t < 20 * 60000))) {
      var pz = cur.promise || Promise.resolve();
      return noObs ? pz : pz.then(function () { return obsOnce(slug); });
    }
    var st = S.fc[slug] = { loading: true, t: Date.now() };
    st.promise = getJSON(JMA + 'forecast/data/forecast/' + pr.office + '.json').then(function (j) {
      st.data = C.parseForecast(slug, j); st.loading = false;
      var d0 = st.data && st.data.days[S.today];
      st.needObs = !(d0 && d0.tmax != null) && S.hour >= 12;
      if (!noObs) return obsOnce(slug);
    }).catch(function () { st.loading = false; st.err = true; });
    return st.promise;
  }
  function obsOnce(slug) {
    var st = S.fc[slug]; if (!st || !st.needObs) return Promise.resolve();
    if (!st.obsPromise) st.obsPromise = loadObserved(slug);
    return st.obsPromise;
  }
  var ltCache = null;
  function latestTime() {
    if (ltCache && Date.now() - ltCache.t < 5 * 60000) return ltCache.p;
    ltCache = { t: Date.now(), p: fetch(JMA + 'amedas/data/latest_time.txt', { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }) };
    ltCache.p.catch(function () { ltCache = null; });
    return ltCache.p;
  }
  function loadObserved(slug) {
    var pr = C.pref(slug);
    return latestTime().then(function (iso) {
      var key = iso.slice(0, 10), h = Math.floor(+iso.slice(11, 13) / 3) * 3;
      if (key !== S.today) return;
      var ymd = key.replace(/-/g, '');
      function chunk(hh) { return getJSON(JMA + 'amedas/data/point/' + pr.am + '/' + ymd + '_' + (hh < 10 ? '0' : '') + hh + '.json'); }
      return chunk(h).catch(function () { return h >= 3 ? chunk(h - 3) : {}; }).then(function (j) {
        var ks = Object.keys(j).sort(), last = ks.length ? j[ks[ks.length - 1]] : null;
        if (last && last.maxTemp && last.maxTemp[0] != null) S.obs[slug] = { key: key, tmax: last.maxTemp[0], tmin: last.minTemp ? last.minTemp[0] : null };
      });
    }).catch(function () { });
  }

  /* ---------- カード（きょうの1枚） ---------- */
  function renderCard() {
    var pr = C.pref(S.slug), key = S.day, b = calc(S.slug, key, S.mode), d = b.d, f = S.fc[S.slug];
    $('bf-date').textContent = fmtDate(key) + (key === S.today ? '・きょう' : key === C.addDays(S.today, 1) ? '・あす' : '');
    $('bf-place').textContent = pname(pr);
    $('bf-idx').textContent = r0(b.index);
    var lv = $('bf-level'); lv.textContent = LV[b.lv]; lv.className = 'lv l' + b.lv;
    $('bf-card').setAttribute('data-lv', b.lv);
    $('bf-say').textContent = sayText(b.index, S.mode);
    $('bf-wx').innerHTML = V.wxHTML(d, key === S.today && S.hour >= 17);
    $('bf-parts').innerHTML = V.partsHTML(b, S.mode);
    var msg = V.statusText(pr, d, issuedOf(S.slug, d), S.mode);
    if (S.mode === 'beer') {
      if (f && f.loading) msg = '気象庁の最新の予報を読み込んでいます…';
      else if (f && f.err) msg = '最新の予報を読み込めませんでした。' + (d.src === 'seed' ? V.issuedStr(S.seed[S.slug].issued) + 'に気象庁が発表した予報で計算しています。' : '平年値で計算しています。');
    }
    $('bf-status').textContent = msg;
    D.querySelectorAll('#bf-modes button').forEach(function (bt) { bt.setAttribute('aria-pressed', bt.dataset.mode === S.mode ? 'true' : 'false'); });
    renderReco(d);
  }
  function renderReco(d) {
    var box = $('bf-reco'); if (!box) return;
    var T = d.T != null ? d.T : d.tn, id = T >= 30 ? 'hassaku' : T >= 25 ? 'gold' : T >= 20 ? 'cha' : T >= 15 ? 'hazy' : T >= 8 ? 'pione' : 'stout', bb = BEERS[id];
    var why = T >= 30 ? '真夏日に' : T >= 25 ? '汗ばむ日に' : T >= 20 ? '過ごしやすい日に' : T >= 15 ? 'おだやかな日に' : T >= 8 ? '肌寒い日に' : '冷えこむ日に';
    box.innerHTML = '<img src="/noh-home/1/img/' + bb[6] + '.webp" alt="" width="46" height="160" loading="lazy" decoding="async">' +
      '<div><p class="reco-h">' + why + '、醸造所から一本</p><p class="reco-n"><a href="/products/' + bb[4] + '/" data-cta="bf-reco-' + id + '"></a><span></span></p><p class="reco-t"></p><p class="reco-p"></p>' +
      '<p class="reco-b"><a href="https://nohbrewery.base.shop/items/' + bb[5] + '" data-cta="bf-reco-buy-' + id + '">オンラインショップで見る</a></p></div>';
    box.querySelector('.reco-n a').textContent = bb[0]; box.querySelector('.reco-n span').textContent = bb[1];
    box.querySelector('.reco-t').textContent = bb[2]; box.querySelector('.reco-p').textContent = '合う料理：' + bb[3];
    tagShop(box);
  }
  function tagShop(root) {
    root.querySelectorAll('a[href*="base.shop"]').forEach(function (a) {
      try { var u = new URL(a.href); if (!u.searchParams.has('utm_source')) { u.searchParams.set('utm_source', 'official_site'); u.searchParams.set('utm_medium', 'referral'); u.searchParams.set('utm_campaign', 'beer_forecast'); u.searchParams.set('utm_content', a.dataset.cta || 'link'); a.href = u.toString(); } } catch (e) { }
    });
  }

  /* ---------- 1週間 ---------- */
  function renderWeek() {
    var ol = $('bf-week'); if (!ol) return; ol.innerHTML = '';
    var rows = weekRows(S.slug, S.mode, 8), scale = V.weekScale(rows);
    rows.forEach(function (r, i) {
      var k = r[0], b = r[1], li = el('li'), bt = el('button', 'wk' + (k === S.day ? ' on' : ''));
      bt.type = 'button'; bt.dataset.k = k; bt.setAttribute('aria-pressed', k === S.day ? 'true' : 'false');
      bt.innerHTML = V.weekInner(k, b, i === 0, scale);
      bt.setAttribute('aria-label', fmtDate(k) + ' 指数 ' + r0(b.index) + '、' + LV[b.lv]);
      li.appendChild(bt); ol.appendChild(li);
    });
    renderCalc(rows);
    var sm = $('bf-sum'); if (sm) sm.textContent = V.summary(C.pref(S.slug), weekRows(S.slug, 'beer', V.DAYS), calc(S.slug, S.today, 'out'), S.hour >= 17);
  }
  function renderCalc(rows) {
    var inp = $('bf-calc-n'), out = $('bf-calc-out'); if (!inp || !out) return;
    var n = parseFloat(inp.value); out.innerHTML = '';
    if (!(n > 0)) { out.appendChild(el('li', 'empty', 'ふだんの1日の本数（杯数）を入れると、これからの1週間の目安が出ます。')); return; }
    rows.forEach(function (r) {
      var li = el('li'); li.appendChild(el('span', null, fmtDate(r[0]))); li.appendChild(el('b', null, '約' + Math.round(n * r[1].index / 100).toLocaleString('ja-JP')));
      out.appendChild(li);
    });
  }

  /* ---------- 12か月の暦 ---------- */
  function reason(key) {
    var q = C.parts(key), md = q.m * 100 + q.d, f = C.thirdSundayJune(q.y), K = S.P[S.mode];
    if (md === 1224 || md === 1225) return 'クリスマス'; if (md >= 1226 && md <= 1231) return '年末'; if (md >= 101 && md <= 103) return '正月'; if (md >= 811 && md <= 815) return 'お盆';
    if (md >= 429 && md <= 505) return '大型連休';
    /* 父の日は、効果がはっきり出た「家で飲む」だけ（お店は係数が0） */
    if (key === f && K.fathers_sun) return '父の日'; if (key === C.addDays(f, -1) && K.fathers_sat) return '父の日の前日';
    /* 3連休（月曜が祝日）の金・土・日。効果のある日だけ（お店は日曜だけ） */
    var w = C.wd(key), h = C.isHol(key);
    if (w >= 4 && !(w === 4 && h) && C.isHol(C.addDays(key, 7 - w)) && K.ren[w - 4]) return w === 4 ? '3連休の前の日' : '3連休の' + WD[w] + '曜';
    if (h) return '祝日'; if (w < 4 && C.isHol(C.addDays(key, 1))) return '祝日の前の日'; return WD[w] + '曜';
  }
  function fmtDateY(key) { var q = C.parts(key); return (q.y !== C.parts(S.today).y ? q.y + '年' : '') + fmtDate(key); }
  function yearRows() {
    /* 今月の1日から、12か月分（今月をふくむ） */
    var t0 = C.parts(S.today), k = C.keyOf(t0.y, t0.m, 1), endY = t0.y + (t0.m === 1 ? 0 : 1), endM = t0.m === 1 ? 12 : t0.m - 1;
    var end = C.keyOf(endY, endM, new Date(Date.UTC(endY, endM, 0)).getUTCDate()), rows = [], pr = C.pref(S.slug), n = 0;
    while (k <= end && n++ < 400) { var b = C.breakdown(S.mode, S.slug, k, null, null); rows.push({ k: k, v: b.index, lv: C.level(b.index), tn: C.normalTx(pr, k), past: k < S.today }); k = C.addDays(k, 1); }
    return rows;
  }
  function renderCal() {
    var box = $('bf-cal'); if (!box) return; box.innerHTML = '';
    var rows = yearRows(), by = {}, top = rows.filter(function (r) { return !r.past; }).sort(function (a, b) { return b.v - a.v; }).slice(0, 12), topSet = {};
    rows.forEach(function (r) { by[r.k] = r; }); top.forEach(function (r) { topSet[r.k] = 1; });
    var t0 = C.parts(S.today), y = t0.y, m = t0.m, n;
    for (n = 0; n < 12; n++) {
      var wrap = el('div', 'mon'), tb = el('table'), cap = el('caption', null, y + '年' + m + '月'), head = el('tr');
      tb.appendChild(cap); WD.forEach(function (w, i) { var th = el('th', i === 5 ? 'sat' : i === 6 ? 'sun' : null, w); th.scope = 'col'; head.appendChild(th); });
      var thd = el('thead'); thd.appendChild(head); tb.appendChild(thd);
      var body = el('tbody'), first = C.keyOf(y, m, 1), off = C.wd(first), dim = new Date(Date.UTC(y, m, 0)).getUTCDate(), tr = el('tr'), c;
      for (c = 0; c < off; c++) tr.appendChild(el('td'));
      for (var d = 1; d <= dim; d++) {
        var k = C.keyOf(y, m, d), r = by[k], td = el('td');
        var bt = el('button', 'l' + r.lv + (topSet[k] ? ' top' : '') + (r.past ? ' past' : '') + (k === S.today ? ' today' : '') + (k === S.calSel ? ' on' : ''), String(d)); bt.type = 'button'; bt.dataset.k = k;
        bt.setAttribute('aria-label', fmtDate(k) + (k === S.today ? '（きょう）' : '') + ' 指数 ' + r0(r.v) + '、' + LV[r.lv]); td.appendChild(bt);
        tr.appendChild(td);
        if ((off + d) % 7 === 0 && d < dim) { body.appendChild(tr); tr = el('tr'); }
      }
      body.appendChild(tr); tb.appendChild(body); wrap.appendChild(tb); box.appendChild(wrap);
      m++; if (m > 12) { m = 1; y++; }
    }
    S.year = rows; S.yearBy = by; S.yearTop = top;
    var ol = $('bf-top');
    if (ol) {
      ol.innerHTML = '';
      top.slice(0, 10).forEach(function (r) {
        var li = el('li'), bt = el('button'); bt.type = 'button'; bt.dataset.k = r.k;
        bt.innerHTML = '<span></span><small></small><b></b>'; bt.children[0].textContent = fmtDateY(r.k); bt.children[1].textContent = reason(r.k); bt.children[2].textContent = r0(r.v);
        li.appendChild(bt); ol.appendChild(li);
      });
    }
    calDetail(S.calSel && by[S.calSel] ? S.calSel : S.today, true);
  }
  function calDetail(k, quiet) {
    var r = S.yearBy[k], box = $('bf-cal-detail'); if (!r || !box) return; S.calSel = k;
    D.querySelectorAll('#bf-cal button.on').forEach(function (b) { b.classList.remove('on'); });
    var bt = D.querySelector('#bf-cal button[data-k="' + k + '"]'); if (bt) bt.classList.add('on');
    box.innerHTML = '<b></b><span class="lv l' + r.lv + '"></span><span></span>';
    box.children[0].textContent = fmtDateY(k) + (k === S.today ? '・きょう' : '') + '　指数 ' + r0(r.v); box.children[1].textContent = LV[r.lv];
    box.children[2].textContent = reason(k) + '。平年の最高気温 ' + tempStr(r.tn) + (C.isHol(k) ? '、祝日' : '') + '。';
    if (!quiet) ev('bf_cal_day', { day: k });
  }
  function csv() {
    var pr = C.pref(S.slug), L = ['日付,曜日,祝日,クラフトビール指数（家で飲む）,指数（お店で飲む）,平年の最高気温（℃）,計算の前提'], k = S.today, i;
    for (i = 0; i < 366; i++) {
      L.push([k, WD[C.wd(k)], C.isHol(k) ? '祝' : '', r0(C.index('beer', S.slug, k)), r0(C.index('out', S.slug, k)), C.normalTx(pr, k), '平年値（1991-2020年）の気温と雨の日の割合'].join(','));
      k = C.addDays(k, 1);
    }
    L.push('', '"出典：気象庁「平年値（1991〜2020年）」、総務省統計局「家計調査（二人以上の世帯）日別支出」をもとに HIROSHIMA NOH BREWERY が計算。その県の平年の年平均の日＝100。"', '"' + prefUrl(S.slug) + '"');
    dl('craft-beer-index-' + S.slug + '-' + S.today.replace(/-/g, '') + '.csv', 'text/csv;charset=utf-8', '\uFEFF' + L.join('\r\n'));
    ev('bf_save', { kind: 'csv', pref: S.slug });
  }
  function ics() {
    var pr = C.pref(S.slug), top = S.yearTop, L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//HIROSHIMA NOH BREWERY//Craft Beer Forecast//JA', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:クラフトビール予報（' + pr.name + '）'];
    /* 1行は75バイトまで。こえる行は、次の行の頭に空白を入れて折り返す（RFC 5545） */
    var fold = function (line) {
      var out = [], cur = '', n = 0, i, ch, b, lim = 75;
      for (i = 0; i < line.length; i++) {
        ch = line[i]; var cp = line.codePointAt(i); if (cp > 0xFFFF) { ch = line.substr(i, 2); i++; }
        b = cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4;
        if (n + b > lim) { out.push(cur); cur = ' '; n = 1; }
        cur += ch; n += b;
      }
      out.push(cur); return out.join('\r\n');
    };
    var stamp = S.today.replace(/-/g, '') + 'T000000Z';
    top.forEach(function (r) {
      var a = r.k.replace(/-/g, ''), b = C.addDays(r.k, 1).replace(/-/g, '');
      L.push('BEGIN:VEVENT', 'UID:bf-' + S.slug + '-' + a + '@hiroshima-noh-brewery.com', 'DTSTAMP:' + stamp, 'DTSTART;VALUE=DATE:' + a, 'DTEND;VALUE=DATE:' + b,
        'SUMMARY:クラフトビール指数 ' + r0(r.v) + '（' + LV[r.lv] + '）' + pr.name + (S.mode === 'out' ? '・お店で飲む' : ''), 'DESCRIPTION:' + reason(r.k) + '。平年値での目安です。 ' + prefUrl(S.slug), 'TRANSP:TRANSPARENT', 'END:VEVENT');
    });
    L.push('END:VCALENDAR');
    dl('craft-beer-days-' + S.slug + '.ics', 'text/calendar;charset=utf-8', L.map(fold).join('\r\n') + '\r\n');
    ev('bf_save', { kind: 'ics', pref: S.slug });
  }

  /* ---------- 全国の地図（タイル） ---------- */
  function mapKey() { return C.addDays(S.today, S.mapDay); }
  function wxPct(b) { return (b.temp * b.rain - 1) * 100; }
  function wxClass(e) { return e <= -5 ? 1 : e <= -1.5 ? 2 : e < 1.5 ? 3 : e < 5 ? 4 : 5; }
  function sgn(e) { var r = Math.round(e); return (r > 0 ? '+' : r < 0 ? '−' : '±') + Math.abs(r) + '%'; }
  function renderMap() {
    var box = $('bf-map'); if (!box) return;
    var k = mapKey(), list = [], beer = S.mode === 'beer';
    S.P.prefs.forEach(function (pr) {
      var b = calc(pr.slug, k, S.mode), bt = box.querySelector('[data-slug="' + pr.slug + '"]'); if (!bt) return;
      var e = wxPct(b);
      bt.className = 'tile ' + (beer ? 'w' + wxClass(e) : 'l' + b.lv) + (pr.slug === S.slug ? ' on' : '');
      bt.querySelector('b').textContent = beer ? sgn(e) : r0(b.index);
      bt.setAttribute('aria-label', pr.name + (beer ? ' 天気による増減 ' + sgn(e) + '、' : ' ') + '指数 ' + r0(b.index) + '、' + LV[b.lv] + (b.d.src === 'normal' && beer ? '（予報の読みこみ前）' : ''));
      list.push([pr, b, e]);
    });
    var cap = $('bf-map-cap'); if (cap) cap.textContent = fmtDate(k) + (S.mapDay === 0 ? '・きょう' : '・あす') + (beer ? '　天気による増減' : '　指数（全国共通）');
    var lw = $('bf-leg-w'), ll = $('bf-leg-l'); if (lw && ll) { lw.hidden = !beer; ll.hidden = beer; }
    var rk = $('bf-ranks'); if (rk) rk.hidden = !beer;
    var hi = $('bf-rank-hi'), lo = $('bf-rank-lo');
    if (hi && lo && beer) {
      list.sort(function (a, b) { return b[2] - a[2]; });
      var fill = function (ol, arr) {
        ol.innerHTML = ''; arr.forEach(function (x) {
          var li = el('li'), a = el('a'), d = x[1].d; a.href = '/beer-forecast/' + x[0].slug + '/'; a.textContent = x[0].name; li.appendChild(a);
          var df = d.T != null ? Math.round((d.T - d.tn) * 10) / 10 : null;
          var t = d.T != null ? '最高 ' + tempStr(d.show) + V.pt(d) + '（平年差 ' + (df >= 0 ? '+' : '−') + Math.abs(df).toFixed(1) + '℃）' + (d.pop != null ? '・降水確率 ' + Math.round(d.pop * 100) + '%' : '') : '予報の読みこみ前';
          li.appendChild(el('small', null, t)); li.appendChild(el('b', null, sgn(x[2]))); ol.appendChild(li);
        });
      };
      fill(hi, list.slice(0, 5)); fill(lo, list.slice(-5).reverse());
    }
    D.querySelectorAll('#bf-map-day button').forEach(function (b) { b.setAttribute('aria-pressed', (+b.dataset.d === S.mapDay) ? 'true' : 'false'); });
  }
  function loadAll() {
    if (S.allStarted) return; S.allStarted = true;
    var all = S.P.prefs.map(function (p) { return p.slug; }), q = all.slice(), run = 0, note = $('bf-map-st'), si = S.seedIssued;
    var seedStr = si ? '気象庁が' + V.issuedStr(si) + 'に発表した予報です。' : '';
    /* 11時の発表までは、けさの書き出しが最新。47回読みにいかず、それを使う */
    if (si && si.slice(0, 10) === S.today && S.hour < 11) { if (note) note.textContent = seedStr; renderTable(); return; }
    function done() {
      S.allDone = true; if (S.mapDay === 0) loadObsAll();
      renderTable();
      if (!note) return;
      var ng = all.filter(function (s) { return !S.fc[s] || S.fc[s].err || !S.fc[s].data; }).length;
      note.textContent = ng === 0 ? '47都道府県の、最新の予報を反映しました。' : ng >= all.length ? '最新の予報を読みこめませんでした。' + (seedStr || '地図は平年の天気（±0%）のままです。') : (all.length - ng) + '都道府県の最新の予報を反映しました（' + ng + '県は読みこめず、' + (si ? V.issuedStr(si) + '発表の予報' : '±0%') + 'のままです）。';
    }
    function next() {
      if (!q.length) { if (--run <= 0) done(); return; }
      var s = q.shift(); loadForecast(s, S.mapDay !== 0).then(function () { renderMapSoon(); next(); });
    }
    for (var i = 0; i < 6; i++) { run++; next(); }
  }
  /* 地図を「きょう」にしたとき、まだ読んでいない県の実況（きょうの最高気温）を読む */
  function loadObsAll() {
    if (!S.allDone) return;
    var q = S.P.prefs.map(function (p) { return p.slug; }).filter(function (s) { var st = S.fc[s]; return st && st.needObs && !st.obsPromise && dayData(s, S.today).src === 'normal'; });
    function next() { if (!q.length) return; var s = q.shift(); obsOnce(s).then(function () { renderMapSoon(); next(); }); }
    for (var i = 0; i < 6; i++) next();
  }
  /* 47都道府県の1週間（表）と、その上の文。47県の予報がそろったら、最新の数字に置きかえる */
  function renderTable() {
    var t = $('bf-t47'), n = $('bf-nation'); if (!t) return;
    var list = S.P.prefs.map(function (p) { return [p, weekRows(p.slug, 'beer', V.DAYS)]; }), cnt = {}, best = null;
    list.forEach(function (x) { var is = issuedOf(x[0].slug, x[1][1][1].d); if (is && x[1][1][1].d.src !== 'normal') { cnt[is] = (cnt[is] || 0) + 1; if (!best || cnt[is] > cnt[best]) best = is; } });
    if (!best) return;                                                                   /* 予報が1つもないときは、書き出しの表のまま */
    /* 夕方の発表には、きょうの最高気温がない。けさの予報の気温を使った県があれば、そう書く */
    var old = S.seedIssued && S.seedIssued !== best && list.some(function (x) { return x[1][0][1].d.src === 'seed'; });
    t.innerHTML = V.tableHTML(list, best, old ? fmtDate(S.today, false) + 'の最高気温は、' + V.issuedStr(S.seedIssued) + 'の発表の値。' : '');
    if (n) n.textContent = V.nation(list, calc(list[0][0].slug, S.today, 'out'));
  }
  var mapTimer = null;
  function renderMapSoon() { if (mapTimer) return; mapTimer = setTimeout(function () { mapTimer = null; renderMap(); }, 150); }

  /* ---------- 保存とシェア ---------- */
  function shareText() {
    var pr = C.pref(S.slug), b = calc(S.slug, S.day, S.mode);
    return '【クラフトビール予報】' + pr.name + ' ' + fmtDate(S.day) + 'の指数は ' + r0(b.index) + '（' + LV[b.lv] + '）。' + (S.mode === 'out' ? '※お店で飲む指数 ' : '');
  }
  function setShareLinks() {
    var u = encodeURIComponent(prefUrl(S.slug)), t = encodeURIComponent(shareText() + ' #クラフトビール予報');
    var x = $('bf-sh-x'), l = $('bf-sh-line'), f = $('bf-sh-fb');
    if (x) x.href = 'https://twitter.com/intent/tweet?text=' + t + '&url=' + u;
    if (l) l.href = 'https://social-plugins.line.me/lineit/share?url=' + u + '&text=' + t;
    if (f) f.href = 'https://www.facebook.com/sharer/sharer.php?u=' + u;
  }
  function doShare() {
    var data = { title: 'クラフトビール予報', text: shareText(), url: prefUrl(S.slug) };
    ev('bf_share', { method: navigator.share ? 'native' : 'copy', pref: S.slug });
    if (navigator.share) { navigator.share(data).catch(function () { }); return; }
    copyLink();
  }
  function copyLink() {
    var txt = shareText() + ' ' + prefUrl(S.slug);
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function () { toast('文とリンクをコピーしました'); }, function () { toast('コピーできませんでした'); });
    else { var ta = el('textarea'); ta.value = txt; D.body.appendChild(ta); ta.select(); try { D.execCommand('copy'); toast('文とリンクをコピーしました'); } catch (e) { toast('コピーできませんでした'); } ta.remove(); }
  }
  function drawCard() {
    var pr = C.pref(S.slug), b = calc(S.slug, S.day, S.mode), d = b.d, W = 1080, H = 1350, cv = el('canvas'), g = cv.getContext('2d');
    cv.width = W; cv.height = H;
    var bg = '#F7F4EC', ink = '#1F2A1F', sub = '#5C6157', forest = '#2C5F2D', hair = '#D7D2C3';
    var ramp = ['', '#94B766', '#70A149', '#4E8739', '#34692F', '#204B24'];
    var serif = '"NOH Serif","Hiragino Mincho ProN","Yu Mincho","Noto Serif JP","Noto Serif CJK JP",serif', sans = '"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic","Noto Sans JP","Noto Sans CJK JP",Meiryo,sans-serif';
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    g.fillStyle = forest; g.fillRect(0, 0, W, 210);
    g.fillStyle = '#F7F4EC'; g.textBaseline = 'alphabetic';
    g.font = '600 64px ' + serif; g.fillText(fmtDate(S.day), 72, 108);
    g.font = '500 36px ' + sans; g.fillText(pname(pr), 72, 166);
    g.textAlign = 'right'; g.font = '500 30px ' + sans; g.fillText('クラフトビール予報', W - 72, 108); g.textAlign = 'left';
    g.fillStyle = sub; g.font = '500 34px ' + sans; g.fillText(S.mode === 'beer' ? 'クラフトビール指数（家で飲む）' : '指数（お店で飲む）', 72, 286);
    g.fillStyle = ink; g.font = '600 330px ' + serif; var txt = String(r0(b.index)); g.fillText(txt, 60, 580);
    var tw = g.measureText(txt).width;
    g.fillStyle = ramp[b.lv]; g.fillRect(72 + tw + 30, 480, 28, 100);
    g.fillStyle = ink; g.font = '600 56px ' + serif; g.fillText(LV[b.lv], 72 + tw + 80, 560);
    g.fillStyle = sub; g.font = '400 34px ' + sans; g.fillText(sayText(b.index, S.mode), 72, 646);
    var line = []; if (d.code) line.push(C.wxKind(d.code).text); if (d.T != null) line.push('最高 ' + tempStr(d.show) + V.pt(d)); line.push('平年の最高 ' + tempStr(d.tn));
    g.fillStyle = ink; g.font = '500 38px ' + sans; g.fillText(line.join('　'), 72, 712);
    g.strokeStyle = hair; g.lineWidth = 2; g.beginPath(); g.moveTo(72, 756); g.lineTo(W - 72, 756); g.stroke();
    g.fillStyle = sub; g.font = '500 30px ' + sans; g.fillText('これからの1週間', 72, 808);
    var i, x0 = 72, bw = (W - 144) / 8, mx = 0, vals = [];
    for (i = 0; i < 8; i++) { var k = C.addDays(S.today, i), bb = calc(S.slug, k, S.mode); vals.push([k, bb]); mx = Math.max(mx, bb.index); }
    var sc = Math.max(200, Math.ceil(mx / 50) * 50), base = 1096, hmax = 200;
    vals.forEach(function (v, i) {
      var h = Math.max(6, v[1].index / sc * hmax), x = x0 + i * bw + bw * 0.22, w = bw * 0.56, q = C.parts(v[0]);
      g.fillStyle = ramp[v[1].lv]; g.fillRect(x, base - h, w, h);
      g.fillStyle = ink; g.textAlign = 'center'; g.font = '600 34px ' + sans; g.fillText(String(r0(v[1].index)), x + w / 2, base - h - 14);
      g.fillStyle = sub; g.font = '400 28px ' + sans; g.fillText(q.m + '/' + q.d, x + w / 2, base + 38); g.fillText(WD[C.wd(v[0])], x + w / 2, base + 74);
    });
    g.textAlign = 'left'; g.fillStyle = sub; g.font = '400 24px ' + sans;
    g.fillText('その県の平年の平均的な日を100とした目安です。', 72, 1226);
    g.fillText('気象庁の予報・平年値と、総務省「家計調査」から計算しています。', 72, 1260);
    g.fillStyle = ink; g.font = '700 28px ' + sans; g.fillText('HIROSHIMA NOH BREWERY', 72, H - 40);
    g.textAlign = 'right'; g.font = '400 26px ' + sans; g.fillStyle = sub; g.fillText('hiroshima-noh-brewery.com/beer-forecast/', W - 72, H - 40);
    return cv;
  }
  function saveImage() {
    var go = function () {
      var cv = drawCard(), name = 'craft-beer-forecast-' + S.slug + '-' + S.day.replace(/-/g, '') + '.png';
      cv.toBlob(function (blob) {
        if (!blob) { toast('画像を作れませんでした'); return; }
        var file = null; try { file = new File([blob], name, { type: 'image/png' }); } catch (e) { }
        if (file && navigator.canShare && navigator.canShare({ files: [file] }) && /Android|iPhone|iPad/.test(navigator.userAgent)) {
          navigator.share({ files: [file], title: 'クラフトビール予報', text: shareText() + ' ' + prefUrl(S.slug) }).catch(function () { });
        } else { var a = el('a'), url = URL.createObjectURL(blob); a.href = url; a.download = name; D.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(url); }, 4000); toast('画像を保存しました'); }
      }, 'image/png');
      ev('bf_save', { kind: 'image', pref: S.slug });
    };
    if (D.fonts && D.fonts.load) D.fonts.load('600 64px "NOH Serif"').then(go, go); else go();
  }

  /* ---------- 都道府県の切り替え ---------- */
  function renderAll() { renderCard(); renderWeek(); setShareLinks(); renderMapSoon(); }
  function setPref(slug, user) {
    if (!C.pref(slug)) return;
    if (B.dataset.page === 'pref' && slug !== B.dataset.pref) { save('pref', slug); location.href = '/beer-forecast/' + slug + '/'; return; }
    S.slug = slug; if (user) { save('pref', slug); ev('bf_pref', { pref: slug }); }
    var sel = $('bf-pref'); if (sel && sel.value !== slug) sel.value = slug;
    var more = $('bf-more'); if (more) { more.href = '/beer-forecast/' + slug + '/'; more.textContent = C.pref(slug).name + 'のくわしいページ（月ごとの表・統計）'; }
    D.querySelectorAll('[data-pname]').forEach(function (e) { e.textContent = C.pref(slug).name; });
    if (B.dataset.page === 'hub' && user && history.replaceState) history.replaceState(null, '', '?pref=' + slug);
    renderAll(); renderCal();
    loadForecast(slug).then(function () { if (S.slug === slug) renderAll(); });
  }
  function nearest(lat, lon) {
    var best = null, bd = 1e9;
    S.P.prefs.forEach(function (p) { var dx = (p.lon - lon) * Math.cos(lat * Math.PI / 180), dy = p.lat - lat, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = p.slug; } });
    return best;
  }

  /* ---------- はじまり ---------- */
  function start(P, T) {
    S.P = P; C.init(P);
    /* 毎朝の書き出し：最新の予報を読むまでのあいだと、読めなかったときに使う */
    if (T && T.prefectures) { T.prefectures.forEach(function (o) { var sd = C.seedOf(o); if (sd && sd.issued) S.seed[o.slug] = sd; }); S.seedIssued = T.issued || null; }
    var now = C.jstNow(); S.today = now.key; S.hour = now.hour; S.day = S.today; S.mapDay = now.hour >= 17 ? 1 : 0;
    var qs = new URLSearchParams(location.search), want = B.dataset.pref || qs.get('pref') || load('pref') || 'hiroshima';
    if (!C.pref(want)) want = 'hiroshima';
    var m = load('mode'); if (m === 'out' || m === 'beer') S.mode = m;
    B.classList.add('bf-ready');

    var sel = $('bf-pref'); if (sel) sel.addEventListener('change', function () { setPref(sel.value, true); });
    var geo = $('bf-geo');
    if (geo) {
      if (!navigator.geolocation) geo.hidden = true;
      geo.addEventListener('click', function () {
        geo.disabled = true; geo.textContent = '現在地を確認中…';
        navigator.geolocation.getCurrentPosition(function (p) { geo.disabled = false; geo.textContent = '現在地から選ぶ'; setPref(nearest(p.coords.latitude, p.coords.longitude), true); },
          function () { geo.disabled = false; geo.textContent = '現在地から選ぶ'; toast('現在地を取得できませんでした。一覧から選んでください。'); }, { timeout: 8000, maximumAge: 600000 });
      });
    }
    var modes = $('bf-modes'); if (modes) modes.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-mode]'); if (!b) return; S.mode = b.dataset.mode; save('mode', S.mode); ev('bf_mode', { mode: S.mode }); renderAll(); renderCal();
    });
    /* 「お店・酒販店・醸造所の使い方」のボタン：その指数に切りかえて、カードへ */
    D.querySelectorAll('[data-go]').forEach(function (b) { b.addEventListener('click', function () {
      S.mode = b.dataset.go; save('mode', S.mode); ev('bf_trade', { mode: S.mode }); renderAll(); renderCal(); $('bf-card').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }); });
    var wk = $('bf-week'); if (wk) wk.addEventListener('click', function (e) { var b = e.target.closest('button[data-k]'); if (!b) return; S.day = b.dataset.k; renderCard(); renderWeek(); setShareLinks(); var c = $('bf-card'); if (c && c.getBoundingClientRect().top < 0) c.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    var cal = $('bf-cal'); if (cal) cal.addEventListener('click', function (e) { var b = e.target.closest('button[data-k]'); if (b) calDetail(b.dataset.k); });
    var top = $('bf-top'); if (top) top.addEventListener('click', function (e) { var b = e.target.closest('button[data-k]'); if (b) { calDetail(b.dataset.k); var t = D.querySelector('#bf-cal button[data-k="' + b.dataset.k + '"]'); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' }); } });
    var map = $('bf-map'); if (map) map.addEventListener('click', function (e) { var b = e.target.closest('button[data-slug]'); if (!b) return; setPref(b.dataset.slug, true); var c = $('bf-card'); if (c) c.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    var md = $('bf-map-day'); if (md) md.addEventListener('click', function (e) { var b = e.target.closest('button[data-d]'); if (!b) return; S.mapDay = +b.dataset.d; renderMap(); if (S.mapDay === 0) loadObsAll(); });
    var acts = { 'bf-save-img': saveImage, 'bf-share': doShare, 'bf-copy': copyLink, 'bf-csv': csv, 'bf-ics': ics, 'bf-print': function () { window.print(); } };
    /* 印刷のあいだは、質問の答えを開いておく */
    var opened = [];
    window.addEventListener('beforeprint', function () { opened = []; document.querySelectorAll('main details:not([open])').forEach(function (d) { d.open = true; opened.push(d); }); });
    window.addEventListener('afterprint', function () { opened.forEach(function (d) { d.open = false; }); opened = []; });
    Object.keys(acts).forEach(function (id) { var b = $(id); if (b) b.addEventListener('click', acts[id]); });
    var inp = $('bf-calc-n'); if (inp) { var v = load('calc'); if (v) inp.value = v; inp.addEventListener('input', function () { save('calc', inp.value); renderWeek(); }); }
    D.addEventListener('click', function (e) { var a = e.target.closest('a[data-cta]'); if (a) ev(a.hostname && /base\.shop$/.test(a.hostname) ? 'shop_click' : 'cta_click', { cta_id: a.dataset.cta, link_url: a.href }); });
    tagShop(D);

    setPref(want, false);
    var jp = $('bf-japan');
    if (jp) { if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { io.disconnect(); loadAll(); } }, { rootMargin: '300px' }); io.observe(jp); } else loadAll(); }
    /* 日付が変わったら、開いたままの画面も新しい日にする */
    setInterval(function () { var n = C.jstNow(); S.hour = n.hour; if (n.key !== S.today) { S.today = n.key; S.day = n.key; S.fc = {}; S.obs = {}; setPref(S.slug, false); } }, 10 * 60000);
  }

  /* 計測（GA4）：公式サイトの上だけで動かす。読み込みはページの表示のあと。 */
  if (live) {
    window.dataLayer = window.dataLayer || []; window.gtag = window.gtag || function () { dataLayer.push(arguments); };
    gtag('js', new Date()); gtag('config', 'GT-TBWW5R4');
    var lg = function () { var s = D.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=GT-TBWW5R4'; D.head.appendChild(s); };
    if (D.readyState === 'complete') setTimeout(lg, 1); else addEventListener('load', function () { setTimeout(lg, 1); }, { once: true });
  }
  var top = D.querySelector('.top'); if (top) { var onS = function () { top.classList.toggle('solid', scrollY > 40); }; addEventListener('scroll', onS, { passive: true }); onS(); }
  var menu = D.querySelector('.menu'); if (menu) menu.querySelectorAll('nav a').forEach(function (a) { a.addEventListener('click', function () { menu.open = false; }); });

  /* リンクから開いたとき（#trade など）：あとから中身が入って高さが変わっても、目的の欄に合わせておく。見る人が自分で動かしたら、そこでやめる */
  (function () {
    var t = location.hash.length > 1 && D.getElementById(location.hash.slice(1)), nv = performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
    if (!t || !('ResizeObserver' in window) || (nv && nv.type !== 'navigate')) return;
    /* 合図には pointerdown だけを使い、once も使わない（iPhoneのブラウザーで、最初の1回のタップが効かなくなったため） */
    var on = true, ro = new ResizeObserver(function () { if (on) t.scrollIntoView({ block: 'start', behavior: 'instant' }); }), stop = function () { on = false; };
    ['pointerdown', 'wheel', 'keydown'].forEach(function (e) { addEventListener(e, stop, { passive: true }); });
    ro.observe(D.querySelector('main')); setTimeout(function () { stop(); ro.disconnect(); }, 6000);
  })();

  var src = B.getAttribute('data-params'), srcT = B.getAttribute('data-today');
  function todayFile() {
    if (!srcT) return Promise.resolve(null);
    /* 毎日中身が変わるので、手もとの控えが古くないか、毎回たしかめる（no-cache）。1.5秒で来なければ待たない */
    return Promise.race([fetch(srcT, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }), new Promise(function (ok) { setTimeout(function () { ok(null); }, 1500); })]);
  }
  if (src) Promise.all([fetch(src).then(function (r) { return r.json(); }), todayFile()]).then(function (a) { start(a[0], a[1]); }).catch(function () { var s = $('bf-status'); if (s) s.textContent = 'データを読み込めませんでした。時間をおいて、もう一度開いてください。'; });
})();
