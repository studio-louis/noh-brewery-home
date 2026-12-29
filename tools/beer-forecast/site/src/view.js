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
