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
