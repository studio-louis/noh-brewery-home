{
const BEERS = [{"id": "hassaku", "name": "HASSAKU SAISON", "style": "Saison", "abv": "5.4%", "aw": ["2025", "Gold"], "b": 3, "k": 4, "a": 4, "why": "Hassaku peel and juice up front, with sansho pepper close behind.", "pair": ["Salt-grilled chicken", "White-fish sashimi", "Thai food"], "item": "https://nohbrewery.base.shop/items/147320402", "alt": "A bottle of HASSAKU SAISON", "f": "#E0B04E", "t": "#1F2A1F", "w": 344, "h": 1200, "aroma": ["citrus"], "aroma2": [], "food": ["wa", "ethnic"]}, {"id": "pione", "name": "Pione Ale", "style": "Amber ale", "abv": "5.5%", "aw": ["2025", "Silver"], "b": 1, "k": 3, "a": 4, "why": "Miyoshi’s Pione grapes, fermented together with the malt for a wine-like depth.", "pair": ["Prosciutto", "Camembert", "Duck", "Braised pork belly"], "item": "https://nohbrewery.base.shop/items/147321001", "alt": "A bottle of Pione Ale", "f": "#5A2131", "t": "#F3E8D8", "w": 348, "h": 1200, "aroma": ["fruit"], "aroma2": [], "food": ["cheese"]}, {"id": "hazy", "name": "Hazy Pione", "style": "Hazy ale", "abv": "5.1%", "aw": ["2026", "Bronze"], "b": 1, "k": 4, "a": 5, "why": "The most fragrant of the six, with a round, soft texture.", "pair": ["Prosciutto", "Mozzarella", "Spicy Southeast Asian food"], "item": "https://nohbrewery.base.shop/items/147331583", "alt": "A bottle of Hazy Pione", "f": "#ECCDBD", "t": "#1F2A1F", "w": 345, "h": 1200, "aroma": ["fruit"], "aroma2": [], "food": ["cheese", "ethnic"]}, {"id": "cha", "name": "CHA IPA", "style": "Session IPA", "abv": "5%", "aw": ["2024", "Bronze"], "b": 3, "k": 2, "a": 4, "why": "Brewed with plenty of tea made from yacon leaves grown in Miyoshi.", "pair": ["Japanese fried chicken", "Gyoza", "Dashi omelette"], "item": "https://nohbrewery.base.shop/items/133490396", "alt": "A bottle of CHA IPA", "f": "#84653A", "t": "#F7EEDC", "w": 343, "h": 1200, "aroma": ["roast"], "aroma2": [], "food": ["fry", "wa"]}, {"id": "gold", "name": "Mochimugi GOLD", "style": "Golden ale", "abv": "5%", "aw": null, "b": 2, "k": 2, "a": 3, "why": "Round waxy barley and a creamy head, with a hint of yuzu.", "pair": ["Tempura", "Salted yakitori", "Oden hot pot"], "item": "https://nohbrewery.base.shop/items/147321425", "alt": "A bottle of Mochimugi GOLD", "f": "#E7DEBF", "t": "#1F2A1F", "w": 353, "h": 1200, "aroma": ["malt"], "aroma2": ["citrus"], "food": ["wa", "fry"]}, {"id": "stout", "name": "Caramel Honey Stout", "style": "Stout", "abv": "6.2%", "aw": ["2023", "Silver"], "b": 4, "k": 5, "a": 4, "why": "Toasted caramel first, then honey blossom. The fullest body of the six.", "pair": ["Chocolate", "Yakitori with sweet soy", "Aged cheese"], "item": "https://nohbrewery.base.shop/items/147330966", "alt": "A bottle of Caramel Honey Stout", "f": "#1C1510", "t": "#F1E6D2", "w": 346, "h": 1200, "aroma": ["roast"], "aroma2": [], "food": ["sweet", "fry"]}];
const T = {"you": "Your bottle", "sep": " / ", "of": [": ", " out of 5"], "taste": ["Bitter", "Body", "Aroma"], "pair": "Goes well with", "buy": "Buy online", "price": "<small class=\"cur\">¥</small>660<small>tax incl.</small>", "off": "A little more bitter than you asked for, but the best match for the aroma and food you chose.", "next": "For a second bottle, <a href=\"#b-{id}\">{name}</a>. Can’t decide? <a href=\"https://nohbrewery.base.shop/items/68802864\" data-cta=\"en-finder-set\">Try all six</a>.", "shop": "Buy this beer", "gift": "For a gift, there’s also the <a href=\"https://nohbrewery.base.shop/items/68802864\" data-cta=\"en-season-set\">six-beer tasting set</a>.", "free": "Free shipping from ¥7,000"};
const CFG = {"ga": "GT-TBWW5R4", "hosts": ["hiroshima-noh-brewery.com", "www.hiroshima-noh-brewery.com"], "ye": "2026-12-29T12:00:00+09:00", "lang": "en", "c": "en-", "camp": "hp_2026_en"};
const $ = s => document.querySelector(s);
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const live = CFG.hosts.includes(location.hostname);

/* GA4: only on the live domain; the library loads after the page so it never slows the first view */
window.nohEvents = [];
const ev = (name, params = {}) => {
  window.nohEvents.push([name, params]);
  if (live && CFG.ga && window.gtag) gtag('event', name, params);
};
if (live && CFG.ga && window.gtag) {
  gtag('js', new Date());
  gtag('config', CFG.ga);
  const load = () => { const s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + CFG.ga; document.head.appendChild(s); };
  const later = () => (window.requestIdleCallback ? requestIdleCallback(load, {timeout: 3000}) : setTimeout(load, 1));
  if (document.readyState === 'complete') later(); else addEventListener('load', later, {once: true});
}

/* one listener for every tracked click */
document.addEventListener('click', e => {
  const a = e.target.closest('a'); if (!a) return;
  const cta = a.dataset.cta || 'link';
  if (a.dataset.cta) ev('cta_click', {cta_id: cta});   /* the same event as on every other page of the site */
  if (a.dataset.ev) return ev(a.dataset.ev, {cta, link_url: a.href});
  if (a.hostname.endsWith('base.shop')) return ev('shop_click', {cta, link_url: a.href});
});

/* time-limited lines (year-end hours) appear and disappear by themselves */
const now = Date.now();
yearEnd();

/* utm on every BASE link */
const tag = root => root.querySelectorAll('a[href*="base.shop"]').forEach(a => {
  try {
    const u = new URL(a.href);
    if (!u.searchParams.has('utm_source')) {
      u.searchParams.set('utm_source', 'official_site'); u.searchParams.set('utm_medium', 'referral');
      u.searchParams.set('utm_campaign', CFG.camp); u.searchParams.set('utm_content', a.dataset.cta || 'link');
      a.href = u.toString();
    }
  } catch (e) {}
});

/* header + hero parallax */
const top = $('.top');
const layers = [...document.querySelectorAll('.hero .pl0,.hero .pl1,.hero .pl2,.hero .pl3,.hero .near')];
const speed = {pl0: .3, pl1: .22, pl2: .15, pl3: .09, near: -.03};
let ticking = false;
const onScroll = () => {
  if (ticking) return; ticking = true;
  requestAnimationFrame(() => {
    const y = scrollY;
    top.classList.toggle('solid', y > 40);
    if (!reduce && y < innerHeight * 1.2) layers.forEach(l => { l.style.transform = `translateY(${(y * speed[l.classList[0]]).toFixed(1)}px)`; });
    ticking = false;
  });
};
addEventListener('scroll', onScroll, {passive: true});
onScroll();

/* mobile menu closes after a tap */
const menu = $('.menu');
menu?.querySelectorAll('nav a').forEach(a => a.addEventListener('click', () => menu.removeAttribute('open')));

/* beer finder */
const form = $('#finder-form'), out = $('#finder-result');
let last = {};
const target = {low: 1, mid: 2.5, high: 4};
const score = (b, q) => {
  let s = 4 - Math.abs(b.b - target[q.bitter]) * 1.5;
  if (b.aroma.includes(q.aroma)) s += 3; else if (b.aroma2.includes(q.aroma)) s += 1.5;
  if (b.food.includes(q.food)) s += 2;
  return s + b.a * 0.1;
};
const dots = (l, v) => `<dt>${l}</dt><dd><span class="dt" role="img" aria-label="${l}${T.of[0]}${v}${T.of[1]}">${'<i class="on"></i>'.repeat(v)}${'<i></i>'.repeat(5 - v)}</span></dd>`;
const render = () => {
  const fd = new FormData(form);
  const q = {bitter: fd.get('bitter') || 'low', aroma: fd.get('aroma') || 'fruit', food: fd.get('food') || 'cheese'};
  const ranked = BEERS.map(b => [score(b, q), b]).sort((x, y) => y[0] - x[0]);
  const best = ranked[0][1], second = ranked[1][1];
  last = {name: best.name};
  const aw = best.aw ? `JGBA ${best.aw[0]} ${best.aw[1]}${T.sep}` : '';
  const off = Math.abs(best.b - target[q.bitter]) >= 2 ? `<p class="note">${T.off}</p>` : '';
  out.style.setProperty('--f', best.f); out.style.setProperty('--t', best.t);
  out.innerHTML = `<div class="r-art"><img class="rbtl" src="/noh-home/1/img/b-${best.id}.webp" width="${best.w}" height="${best.h}" alt="${best.alt}"></div>
<div class="r-txt">
  <p class="r-k">${T.you}</p>
  <p class="cat">${aw}${best.style}${T.sep}${best.abv}</p>
  <h3>${best.name}</h3>
  <p class="why">${best.why}</p>${off}
  <dl class="taste">${dots(T.taste[0], best.b)}${dots(T.taste[1], best.k)}${dots(T.taste[2], best.a)}</dl>
  <ul class="pair" aria-label="${T.pair}">${best.pair.map(x => `<li>${x}</li>`).join('')}</ul>
  <div class="buy"><p class="price">${T.price}</p><a class="btn-b" href="${best.item}" data-cta="${CFG.c}finder">${T.buy}</a></div>
  <p class="next">${T.next.replace('{id}', second.id).replace('{name}', second.name)}</p>
</div>`;
  tag(out);
};
form.addEventListener('change', render);
form.addEventListener('submit', e => e.preventDefault());
/* same event names as the site's other beer finder: quiz_answer once per question, quiz_result when all three are answered (a click on an already-chosen option counts) */
const touched = new Set();
form.addEventListener('click', e => {
  const r = e.target.closest('input[type=radio]'); if (!r) return;
  const before = touched.size; touched.add(r.name);
  if (touched.size > before) ev('quiz_answer', {q: touched.size, a: r.value});
  if (before < 3 && touched.size === 3) setTimeout(() => ev('quiz_result', {beer: last.name}), 0);
});
render();

/* seasonal band: Nov–Dec gift is in the HTML; other months feature one beer */
const SEASONS = [{"m": [1, 2], "id": "stout", "t": "Winter nights,<br>honey and caramel.", "x": "A dark beer with our own caramel and Hiroshima honey. It smells sweet and drinks surprisingly dry. Take it slowly, with chocolate or aged cheese."}, {"m": [3, 4, 5], "id": "hassaku", "t": "Spring tables,<br>a hassaku saison.", "x": "Cherry-blossom season and new beginnings. Brewed with Hiroshima hassaku citrus and sansho pepper, it keeps a spring table fresh."}, {"m": [6, 7], "id": "cha", "t": "After the rains,<br>an IPA scented with tea.", "x": "Toasty yacon tea from Miyoshi, with the scent of hops. The finish is light, just right with fried chicken and gyoza."}, {"m": [8], "id": "hazy", "t": "Summer nights,<br>a haze of Pione.", "x": "A soft, hazy ale that brings out the scent of Pione grapes, with gentle bitterness. Serve it well chilled, with spicy food or prosciutto."}, {"m": [9, 10], "id": "pione", "t": "Harvest time,<br>in a glass of amber.", "x": "Miyoshi’s Pione grapes, fermented together with the malt for a wine-like depth. Very little bitterness."}];
/* the month in Japan; once the year's orders have closed, January's beer takes over */
const closed = Date.parse(CFG.ye), month = now >= closed && now < closed + 7 * 864e5 ? 1 : new Date(now + 324e5).getUTCMonth() + 1;
const s = SEASONS.find(x => x.m.includes(month));
if (s) {
  const b = BEERS.find(x => x.id === s.id);
  $('#h-season').innerHTML = s.t;
  $('#s-tx').textContent = s.x;
  const cta = $('#s-cta'); cta.textContent = T.shop; cta.href = b.item; cta.dataset.cta = CFG.c + 'season-' + b.id;
  $('#s-sub').innerHTML = T.gift;
  $('#s-ship').innerHTML = `<b>${T.price}</b><a href="#ship">${T.free}</a>`;
  $('.s-free').remove();
  document.querySelectorAll('.s-seal').forEach(x => { x.hidden = !x.hidden; });
  /* the beer beside its glass, borrowed from its own plate */
  const plate = $('#b-' + b.id), solo = document.createElement('div');
  solo.className = 'solo' + (plate.classList.contains('dk') ? ' dk' : ''); solo.style.setProperty('--f', b.f);
  solo.append(plate.querySelector('.duo').cloneNode(true));
  $('#s-vis').replaceChildren(solo);
}

tag(document);
}