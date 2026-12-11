/* EU Tokenized Funds: site logic. Data comes from site_data.js, written by the pipeline. */
(() => {
  'use strict';
  const D = window.SITE_DATA;
  if (!D) { document.body.insertAdjacentHTML('afterbegin', '<p style="padding:20px">Data file missing: run the pipeline with --json.</p>'); return; }
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (n, d = 0) => n == null ? '–' : Number(n).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
  const NS = 'http://www.w3.org/2000/svg';
  const svg = (tag, attrs = {}, parent) => { const el = document.createElementNS(NS, tag); for (const k in attrs) el.setAttribute(k, attrs[k]); if (parent) parent.appendChild(el); return el; };
  const Q = name => { const q = D.queries[name]; return q.rows.map(r => Object.fromEntries(q.columns.map((c, i) => [c, r[i]]))); };
  const inst = D.instruments;
  const funds = inst.filter(i => i.product_family === 'FUND');
  const bonds = inst.filter(i => i.product_family === 'BOND');
  const LABEL = { NATIVE_FUND: 'Native fund', TOKENIZED_SHARE_CLASS: 'Share class', MIRROR_TOKEN: 'Mirror token', DIGITAL_BOND: 'Digital bond',
    SUPRANATIONAL: 'Supranational', SOVEREIGN: 'Sovereign', AGENCY: 'Public agency', BANK: 'Bank', CORPORATE: 'Corporate',
    CENTRAL_BANK_MONEY: 'Central bank money', COMMERCIAL_BANK_TOKEN: 'Commercial bank token', STABLECOIN: 'Stablecoin', OFF_CHAIN: 'Off-chain euros',
    MMF: 'Money market', BOND_FUND: 'Bond fund', EQUITY_FUND: 'Equity fund', PRIVATE_MARKETS: 'Private markets', ELTIF: 'ELTIF',
    RETAIL: 'Retail', PROFESSIONAL: 'Professional', INSTITUTIONAL: 'Institutional' };
  const L = k => LABEL[k] || k;
  const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

  /* Tooltip */
  const tip = $('#tip');
  const moveTip = e => { const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 12); const y = Math.min(e.clientY + 16, innerHeight - tip.offsetHeight - 12); tip.style.left = x + 'px'; tip.style.top = y + 'px'; };
  const showTip = (html, e) => { tip.innerHTML = html; tip.classList.add('on'); moveTip(e); };
  const hideTip = () => tip.classList.remove('on');
  const hover = (el, html) => {
    el.addEventListener('mouseenter', e => showTip(html, e)); el.addEventListener('mousemove', moveTip); el.addEventListener('mouseleave', hideTip);
    el.addEventListener('focus', () => { const b = el.getBoundingClientRect(); showTip(html, { clientX: b.left + b.width / 2, clientY: b.bottom }); });
    el.addEventListener('blur', hideTip);
  };

  /* Charts are drawn at the real pixel size of their box and redrawn when it changes. */
  const revealed = new WeakSet();
  const responsive = (host, draw) => {
    const fig = host.closest('figure');
    let last = '';
    const run = () => {
      const w = Math.round(host.clientWidth), h = Math.round(host.clientHeight);
      if (!w || `${w}x${h}` === last) return; last = `${w}x${h}`;
      host.innerHTML = ''; const s = draw(w, h); host.appendChild(s);
      if (fig && !revealed.has(fig)) fig.classList.add('pending');
    };
    let t; new ResizeObserver(() => { clearTimeout(t); t = setTimeout(run, 60); }).observe(host);
    run();
  };

  /* Key figures (computed from the queries, never typed) */
  const dom = Q('01_fund_market_by_domicile');
  const lu = dom.find(r => r.domicile === 'LU') || {};
  const years = Q('02_launches_by_year');
  const yr = (y, fam) => years.find(r => r.launch_year === y && r.product_family === fam) || {};
  const bondTotal = Q('09_bond_issuers').reduce((s, r) => s + r.total_eur_m, 0);
  const ws = Q('06_white_space');
  const nonCash = ws.filter(r => r.instrument_type !== 'MMF').reduce((s, r) => s + r.n_existing_products, 0);
  $$('[data-k]').forEach(el => { el.textContent = { n_total: inst.length, n_funds: funds.length, n_bonds: bonds.length, n_queries: Object.keys(D.queries).length }[el.dataset.k]; });
  const nEu = funds.filter(f => f.is_eu_eea === 1).length;
  const figures = [
    { n: Math.round(lu.pct_eu_funds), u: '%', t: `of EU-domiciled tokenized funds are in Luxembourg (${lu.n_products} of ${nEu})` },
    { n: yr(2026, 'FUND').n_launches || 0, u: '', t: `fund launches in 2026, up from ${yr(2025, 'FUND').n_launches || 0} in 2025 and ${yr(2024, 'FUND').n_launches || 0} in 2024` },
    { n: bondTotal / 1000, u: 'bn', d: 1, t: `EUR of digital bonds in the database, ${Math.round(100 * (yr(2026, 'BOND').bond_issued_eur_m || 0) / bondTotal)}% of it issued in 2026` },
    { n: nonCash, u: '', t: 'tokenized bond, equity, private-market or ELTIF funds in the EU sample' },
  ];
  $('#figures').innerHTML = figures.map((f, i) => `<div class="fig reveal" style="--d:${i * 80}ms"><div class="fig__n" data-count="${f.n}" data-d="${f.d || 0}">${fmt(f.n, f.d || 0)}<small>${f.u}</small></div><p class="fig__t">${esc(f.t)}</p></div>`).join('');

  /* Launches per year */
  responsive($('#chart-years .chart__body'), (W, H) => {
    const ys = [...new Set(years.map(r => r.launch_year))].sort();
    const m = { t: 24, r: 6, b: 30, l: 26 };
    const max = Math.ceil(Math.max(...years.map(r => r.n_launches)) / 2) * 2;
    const s = svg('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Launches per year. ' + ys.map(y => `${y}: ${yr(y, 'FUND').n_launches || 0} funds, ${yr(y, 'BOND').n_launches || 0} bonds`).join('; ') });
    const iw = W - m.l - m.r, ih = H - m.t - m.b, step = iw / ys.length, bw = Math.max(8, Math.min(40, step * 0.3));
    const yv = v => m.t + ih - (v / max) * ih;
    for (let v = 0; v <= max; v += 2) { svg('line', { class: 'gridline', x1: m.l, x2: W - m.r, y1: yv(v), y2: yv(v) }, s); svg('text', { x: m.l - 8, y: yv(v) + 4, 'text-anchor': 'end' }, s).textContent = v; }
    ys.forEach((y, i) => {
      const cx = m.l + step * i + step / 2;
      [['FUND', css('--g-700'), -bw - 2], ['BOND', css('--g-300'), 2]].forEach(([fam, fill, dx]) => {
        const r = yr(y, fam); if (!r.n_launches) return;
        const rect = svg('rect', { class: 'bar bar--v', x: cx + dx, y: yv(r.n_launches), width: bw, height: ih + m.t - yv(r.n_launches), fill, tabindex: 0 }, s);
        hover(rect, `<b>${y}, ${fam === 'FUND' ? 'tokenized funds' : 'digital bonds'}</b>${r.n_launches} launches, ${r.cumulative_launches} in total so far${r.bond_issued_eur_m ? `<br>EUR ${fmt(r.bond_issued_eur_m)}m issued` : ''}`);
        svg('text', { class: 'val', x: cx + dx + bw / 2, y: yv(r.n_launches) - 7, 'text-anchor': 'middle' }, s).textContent = r.n_launches;
      });
      svg('text', { x: cx, y: H - 9, 'text-anchor': 'middle' }, s).textContent = y;
    });
    svg('line', { class: 'baseline', x1: m.l, x2: W - m.r, y1: m.t + ih, y2: m.t + ih }, s);
    return s;
  });

  /* Domicile */
  const NAMES = { LU: 'Luxembourg', IE: 'Ireland', FR: 'France', KY: 'Cayman Islands' };
  responsive($('#chart-domicile .chart__body'), (W) => {
    const rowH = 40, H = dom.length * rowH, lw = 112;
    const max = Math.max(...dom.map(r => r.n_products));
    const s = svg('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Fund domicile: ' + dom.map(r => `${NAMES[r.domicile] || r.domicile} ${r.n_products}`).join(', ') });
    dom.forEach((r, i) => {
      const y = i * rowH, w = (W - lw - 36) * r.n_products / max;
      svg('text', { class: 'lbl', x: 0, y: y + 24 }, s).textContent = NAMES[r.domicile] || r.domicile;
      const fill = r.domicile === 'LU' ? css('--g-800') : r.region === 'non-EU' ? css('--g-200') : css('--g-400');
      const rect = svg('rect', { class: 'bar bar--h', x: lw, y: y + 8, width: w, height: 24, fill, tabindex: 0 }, s);
      hover(rect, `<b>${NAMES[r.domicile] || r.domicile}</b>${r.n_products} products${r.region === 'EU/EEA' ? `, ${r.pct_eu_funds}% of EU funds` : ', non-EU benchmark'}<br>${esc(r.issuers)}`);
      svg('text', { class: 'val', x: lw + w + 8, y: y + 25 }, s).textContent = r.n_products;
    });
    $('#chart-domicile .chart__body').style.height = H + 'px';
    return s;
  });
  (function structure() {
    const st = Q('03_fund_structure_choice'), tot = st.reduce((a, r) => a + r.n_products, 0);
    const bg = [css('--g-900'), css('--g-500'), css('--g-200')];
    $('#split-structure').innerHTML = st.map((r, i) => `<div class="${i === 2 ? 'light' : ''}" style="flex:${r.n_products} 1 0;background:${bg[i]}" tabindex="0" data-i="${i}"><span>${r.n_products}</span></div>`).join('');
    $$('#split-structure > div').forEach(el => { const r = st[el.dataset.i]; hover(el, `<b>${L(r.structure)}</b>${r.n_products} products from ${r.n_issuers} issuer${r.n_issuers > 1 ? 's' : ''}, ${r.launched_2026} launched in 2026`); });
    $('#legend-structure').innerHTML = st.map((r, i) => `<span><i style="background:${bg[i]}"></i>${L(r.structure)}: ${Math.round(100 * r.n_products / tot)}% of products, ${r.n_issuers} issuer${r.n_issuers > 1 ? 's' : ''}</span>`).join('');
  })();

  /* Competitors */
  (function competitors() {
    const by = {};
    funds.forEach(f => { (by[f.issuer] ||= { issuer: f.issuer, type: f.issuer_type, hq: f.hq_country, rows: [] }).rows.push(f); });
    const first = g => g.rows.map(r => r.launch_date).filter(Boolean).sort()[0] || '9999';
    const groups = Object.values(by).sort((a, b) => b.rows.length - a.rows.length || first(a).localeCompare(first(b)));
    const dots = n => n ? `<span class="dots" aria-label="${n}">${'<i></i>'.repeat(n)}</span>` : '<span class="dots empty" aria-label="none"></span>';
    $('#comp').innerHTML = `<div class="comp-row head" role="row"><span role="columnheader">Issuer</span><span role="columnheader">Native</span><span role="columnheader">Share class</span><span role="columnheader">Mirror</span><span role="columnheader">Domicile</span><span role="columnheader">Ledgers</span></div>` +
      groups.map(g => {
        const c = k => g.rows.filter(r => r.structure === k).length;
        const doms = [...new Set(g.rows.map(r => r.domicile).filter(Boolean))].join(', ');
        const nets = [...new Set(g.rows.flatMap(r => (r.networks || '').split('; ').filter(Boolean)))];
        const f = first(g);
        return `<div class="comp-row" role="row"><div class="comp-name" role="cell">${esc(g.issuer)}<small>${g.type === 'FINTECH' ? 'Fintech' : 'Asset manager'}, HQ ${esc(g.hq)}${f !== '9999' ? `, since ${esc(f.slice(0, 4))}` : ''}</small></div>
          <div role="cell"><span class="k">Native</span>${dots(c('NATIVE_FUND'))}</div><div role="cell"><span class="k">Share class</span>${dots(c('TOKENIZED_SHARE_CLASS'))}</div><div role="cell"><span class="k">Mirror</span>${dots(c('MIRROR_TOKEN'))}</div>
          <div role="cell" class="dom"><span class="k">Domicile</span>${esc(doms)}</div><div role="cell" class="nets"><span class="k">Ledgers</span>${nets.length ? esc(nets.slice(0, 3).join(', ')) + (nets.length > 3 ? ` and ${nets.length - 3} more` : '') : '<span class="null">not disclosed</span>'}</div></div>`;
      }).join('');
  })();

  /* White space */
  (function whitespace() {
    const types = ['MMF', 'BOND_FUND', 'EQUITY_FUND', 'PRIVATE_MARKETS', 'ELTIF'], segs = ['RETAIL', 'PROFESSIONAL', 'INSTITUTIONAL'];
    let h = '<div class="h" role="columnheader">Product</div>' + segs.map(s => `<div class="h" role="columnheader">${L(s)}</div>`).join('');
    types.forEach(t => {
      h += `<div class="rowh" role="rowheader">${L(t)}</div>`;
      segs.forEach(s => {
        const r = ws.find(x => x.instrument_type === t && x.investor_segment === s) || { n_existing_products: 0, competition: 'open' };
        h += `<div class="cell ${r.competition}" role="cell"><span class="n">${r.n_existing_products}</span><span class="c">${r.competition}</span></div>`;
      });
    });
    $('#ws').innerHTML = h;
    const cash = funds.filter(f => f.instrument_type === 'MMF' || f.instrument_type === 'OTHER').length;
    $('#ws-mmf').textContent = `${cash}/${funds.length}`;
    $('#ws-zero').textContent = nonCash;
  })();

  /* Bonds */
  const bondFill = { SOVEREIGN: css('--g-50'), SUPRANATIONAL: css('--g-200'), AGENCY: css('--g-400'), BANK: css('--g-500'), CORPORATE: css('--g-300') };
  responsive($('#chart-bonds .chart__body'), (W, H) => {
    const pts = bonds.filter(b => b.launch_date && b.size_eur_m);
    const toT = d => { const [y, mo = 7, dd = 1] = d.split('-').map(Number); return new Date(y, mo - 1, dd).getTime(); };
    const m = { t: 22, r: 28, b: 30, l: 50 };
    const t0 = new Date(2018, 9, 1).getTime(), t1 = new Date(2027, 3, 1).getTime();
    const x = t => m.l + (t - t0) / (t1 - t0) * (W - m.l - m.r);
    const lmin = Math.log10(5), lmax = Math.log10(5000);
    const y = v => m.t + (1 - (Math.log10(v) - lmin) / (lmax - lmin)) * (H - m.t - m.b);
    const k = Math.min(1.25, Math.max(0.7, W / 1000));
    const s = svg('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `${pts.length} digital bonds by date and size. Largest: Luxembourg EUR 1.7bn and the ESM EUR 1bn, both October 2026.` });
    [10, 30, 100, 300, 1000, 3000].forEach(v => { svg('line', { class: 'gridline', x1: m.l, x2: W - m.r, y1: y(v), y2: y(v) }, s); svg('text', { x: m.l - 10, y: y(v) + 4, 'text-anchor': 'end' }, s).textContent = v >= 1000 ? (v / 1000) + 'bn' : v + 'm'; });
    for (let yy = 2019; yy <= 2026; yy++) svg('text', { x: x(new Date(yy, 6, 1).getTime()), y: H - 8, 'text-anchor': 'middle' }, s).textContent = yy;
    const xa = x(new Date(2024, 4, 1).getTime()), xb = x(new Date(2024, 11, 1).getTime());
    svg('rect', { x: xa, y: m.t, width: xb - xa, height: H - m.t - m.b, fill: 'rgba(251,243,243,0.06)' }, s);
    svg('text', { x: xa + 6, y: m.t + 14 }, s).textContent = 'ECB DLT trials';
    const xp = x(new Date(2026, 8, 1).getTime());
    svg('line', { x1: xp, x2: xp, y1: m.t, y2: H - m.b, stroke: css('--g-400'), 'stroke-dasharray': '3 4' }, s);
    svg('text', { x: xp - 6, y: H - m.b - 8, 'text-anchor': 'end' }, s).textContent = 'Pontes live';
    pts.sort((a, b) => b.size_eur_m - a.size_eur_m).forEach((b, i) => {
      const r = (5 + Math.sqrt(b.size_eur_m) / 3.2) * k, cx = x(toT(b.launch_date)), cy = y(b.size_eur_m);
      const cbm = b.cash_settlement === 'CENTRAL_BANK_MONEY';
      const c = svg('circle', { class: 'dot', cx, cy, r, tabindex: 0, fill: bondFill[b.issuer_type], 'fill-opacity': .92,
        stroke: cbm ? '#fff' : css('--g-950'), 'stroke-width': cbm ? 2 : 1, style: `transition-delay:${reduce ? 0 : i * 28}ms` }, s);
      hover(c, `<b>${esc(b.instrument)}</b>${esc(b.launch_date)}, EUR ${fmt(b.size_eur_m, b.size_eur_m < 100 ? 1 : 0)}m<br>${esc(b.platform || 'Platform not stated')}, ${esc(b.networks || 'ledger not stated')}<br>Cash leg: ${esc(b.cash_settlement ? L(b.cash_settlement) : 'not disclosed')}`);
      if (b.size_eur_m >= 1000) svg('text', { class: 'val', x: cx - r - 8, y: cy + 4, 'text-anchor': 'end', fill: '#fff', style: 'fill:#fff' }, s).textContent = b.issuer.replace('Grand Duchy of ', '').replace('European Stability Mechanism', 'ESM');
    });
    return s;
  });
  $('#legend-bonds').innerHTML = ['SOVEREIGN', 'SUPRANATIONAL', 'AGENCY', 'BANK', 'CORPORATE'].map(t => `<span><i style="background:${bondFill[t]};border-radius:50%"></i>${L(t)}</span>`).join('') +
    '<span><i style="border:2px solid #fff;border-radius:50%;background:transparent"></i>Cash leg settled in central bank money</span>';
  (function bondFacts() {
    const plat = Q('11_platform_concentration').find(p => p.platform.startsWith('D7')) || {};
    const cbm = bonds.filter(b => b.cash_settlement === 'CENTRAL_BANK_MONEY').length;
    $('#bond-facts').innerHTML = [
      [`EUR ${fmt(bondTotal / 1000, 1)}bn`, `issued across ${bonds.length} digital bonds since 2019, mostly by sovereigns, supranationals and agencies.`],
      [`${Math.round(100 * plat.tokenized_or_issued_eur_m / bondTotal)}%`, `of that volume sits on Clearstream's D7 DLT, including Luxembourg's EUR 1.7bn benchmark.`],
      [`${cbm} of ${bonds.length}`, 'bonds settled their cash leg in central bank money, starting with the 2024 ECB trials.'],
    ].map(([b, p], i) => `<div class="reveal" style="--d:${i * 100}ms"><b>${b}</b><p>${esc(p)}</p></div>`).join('');
  })();

  /* Client: why EUR 12bn */
  responsive($('#client-scale .chart__body'), (W, H) => {
    const lanes = [
      { code: 'D', name: 'Partner-led white label', possible: [0, 9], best: [0, 5], note: 'Best below EUR 5bn, when there may be no money market fund to tokenize' },
      { code: 'A', name: 'Share class of an existing fund', possible: [3, 30], best: [5, 20], note: 'Best from EUR 5bn to 20bn: one fund, one class, existing providers' },
      { code: 'B', name: 'New native fund', possible: [14, 30], best: [20, 30], note: 'Affordable from about EUR 20bn: seed capital and a new operating model' },
    ];
    const narrow = W < 560;
    const m = { t: 34, r: 16, b: 34, l: narrow ? 16 : Math.min(230, W * 0.32) };
    const max = 30, x = v => m.l + v / max * (W - m.l - m.r);
    const laneH = (H - m.t - m.b) / lanes.length, bh = Math.min(30, laneH * 0.36);
    const s = svg('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Best entry route by manager size. Below EUR 5bn: partner white label. EUR 5 to 20bn: share class of an existing fund. Above EUR 20bn: new native fund. The client at EUR 12bn sits in the share-class band.' });
    for (let v = 0; v <= max; v += 5) { svg('line', { class: 'gridline', x1: x(v), x2: x(v), y1: m.t - 6, y2: H - m.b }, s); svg('text', { x: x(v), y: H - 12, 'text-anchor': 'middle' }, s).textContent = v === max ? '30bn+' : v + 'bn'; }
    lanes.forEach((ln, i) => {
      const cy = m.t + laneH * i + laneH / 2;
      const ty = narrow ? cy - bh / 2 - 8 : cy - 2;
      const t = svg('text', { class: 'lbl', x: 0, y: ty }, s); t.textContent = `${ln.code}. ${ln.name}`; t.style.fontWeight = ln.code === 'A' ? 600 : 400;
      if (!narrow) svg('text', { x: 0, y: cy + 16 }, s).textContent = ln.code === 'A' ? 'Recommended' : '';
      const p = svg('rect', { class: 'bar bar--h', x: x(ln.possible[0]), y: cy - bh / 2, width: x(ln.possible[1]) - x(ln.possible[0]), height: bh, fill: css('--g-100'), tabindex: 0 }, s);
      const b = svg('rect', { class: 'bar bar--h', x: x(ln.best[0]), y: cy - bh / 2, width: x(ln.best[1]) - x(ln.best[0]), height: bh, fill: ln.code === 'A' ? css('--g-700') : css('--g-300') }, s);
      [p, b].forEach(el => hover(el, `<b>${ln.code}. ${ln.name}</b>${ln.note}`));
    });
    const cx = x(12);
    svg('line', { x1: cx, x2: cx, y1: m.t - 14, y2: H - m.b, stroke: css('--g-950'), 'stroke-width': 2 }, s);
    const lab = svg('text', { x: cx + 8, y: m.t - 18, 'text-anchor': cx > W - 170 ? 'end' : 'start', style: `fill:${css('--g-950')};font-family:var(--font-display);font-weight:600;font-size:13px` }, s); lab.textContent = 'The client: EUR 12bn';
    return s;
  });
  (function clientMix() {
    const mix = [
      ['EUR money market fund', 2.5, 'Luxembourg UCITS, short-term VNAV. Gets the tokenized share class in phase 1.', css('--g-800')],
      ['Bond funds', 4.0, 'The short-duration bond fund is the phase 3 white-space candidate.', css('--g-500')],
      ['Equity funds', 3.5, 'Not a near-term candidate: no on-chain demand in the data.', css('--g-300')],
      ['Multi-asset and alternatives', 2.0, 'An ELTIF class stays on the watch-list.', css('--g-200')],
    ];
    const tot = mix.reduce((a, m) => a + m[1], 0);
    $('#client-bar').innerHTML = mix.map(m => `<i style="flex:${m[1]} 1 0;background:${m[3]}"></i>`).join('');
    $('#client-rows').innerHTML = mix.map((m, i) => `<div class="client__row" role="listitem" data-i="${i}"><span class="sw" style="background:${m[3]}"></span><b>${esc(m[0])}</b><span class="amt">EUR ${fmt(m[1], 1)}bn</span><span class="pct">${Math.round(100 * m[1] / tot)}%</span><span class="why">${esc(m[2])}</span></div>`).join('');
    const segs = $$('#client-bar i');
    $$('.client__row').forEach(r => {
      r.addEventListener('mouseenter', () => segs.forEach((s, i) => s.classList.toggle('dim', i !== +r.dataset.i)));
      r.addEventListener('mouseleave', () => segs.forEach(s => s.classList.remove('dim')));
    });
  })();

  /* Entry options: weight budget */
  (function options() {
    const CRIT = [
      ['time_to_market', 'Time to market', css('--g-900')], ['cost', 'Cost', css('--g-700')], ['regulatory_risk', 'Regulatory risk', css('--g-600')],
      ['differentiation', 'Differentiation', css('--g-500')], ['distribution_reach', 'Distribution reach', css('--g-400')], ['range_fit', 'Fit with range', css('--g-300')],
    ];
    const keys = CRIT.map(c => c[0]);
    const LIGHT = new Set(['distribution_reach', 'range_fit']);
    const opts = {};
    D.options.forEach(o => { (opts[o.option_code] ||= { code: o.option_code, name: o.option_name, s: {}, why: {} }); opts[o.option_code].s[o.criterion] = o.score; opts[o.option_code].why[o.criterion] = o.rationale; });
    const base = {}; D.options.forEach(o => { base[o.criterion] = Math.round(o.weight * 100); });
    const PRESETS = {
      base: { ...base },
      equal: { time_to_market: 17, cost: 17, regulatory_risk: 17, differentiation: 17, distribution_reach: 16, range_fit: 16 },
      speed: { time_to_market: 30, cost: 25, regulatory_risk: 20, differentiation: 5, distribution_reach: 10, range_fit: 10 },
      diff: { time_to_market: 10, cost: 10, regulatory_risk: 15, differentiation: 35, distribution_reach: 15, range_fit: 15 },
    };
    const w = { ...base };
    const locked = new Set();
    const score = (ww, o) => keys.reduce((a, k) => a + o.s[k] * ww[k], 0) / 100;
    const ranking = ww => Object.values(opts).map(o => ({ code: o.code, v: score(ww, o) })).sort((a, b) => b.v - a.v || a.code.localeCompare(b.code));
    const baseRank = ranking(base);

    // Set one criterion to v and rebalance the unlocked others in proportion, keeping integers that sum to 100.
    const apply = (ww, k, v, lockSet) => {
      const out = { ...ww };
      const others = keys.filter(x => x !== k && !lockSet.has(x));
      const lockedSum = keys.filter(x => x !== k && lockSet.has(x)).reduce((a, x) => a + ww[x], 0);
      const cap = 100 - lockedSum;
      v = Math.max(0, Math.min(cap, Math.round(v)));
      if (!others.length) v = cap;
      out[k] = v;
      const rem = cap - v, cur = others.reduce((a, x) => a + ww[x], 0);
      const raw = others.map(x => ({ x, r: cur ? ww[x] / cur * rem : rem / others.length }));
      raw.forEach(o => { out[o.x] = Math.floor(o.r); });
      let left = rem - raw.reduce((a, o) => a + Math.floor(o.r), 0);
      raw.sort((a, b) => (b.r % 1) - (a.r % 1)).forEach(o => { if (left > 0) { out[o.x]++; left--; } });
      return out;
    };

    /* Build the distribution bar and rows */
    const dist = $('#dist'), rows = $('#alloc-rows');
    dist.innerHTML = CRIT.map(([k, n, c]) => `<div class="dist__seg ${LIGHT.has(k) ? 'light' : ''}" data-k="${k}" style="background:${c}"><b></b><span>${n}</span></div>`).join('') +
      CRIT.slice(0, -1).map((c, i) => `<button type="button" class="dist__h" data-i="${i}" role="slider" aria-valuemin="0" aria-valuemax="100"><span class="dist__readout"></span></button>`).join('');
    const lockIcon = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="7" width="10" height="7"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2"/></svg>';
    rows.innerHTML = CRIT.map(([k, n, c]) => `<div class="arow" data-k="${k}">
        <span class="sw" style="background:${c}"></span>
        <span class="arow__name">${n}<small>Base case ${base[k]}</small></span>
        <div class="stepper"><button type="button" data-step="-1" aria-label="Lower ${n} by 1 point">−</button><label><span class="sr">${n} weight in points</span><input type="number" inputmode="numeric" min="0" max="100" step="1" data-k="${k}"><span class="unit">pts</span></label><button type="button" data-step="1" aria-label="Raise ${n} by 1 point">+</button></div>
        <div class="arow__share" aria-hidden="true"><i style="background:${c}"></i><em style="left:${Math.min(100, base[k] * 2)}%" title="Base case"></em></div>
        <button type="button" class="lock" aria-pressed="false" aria-label="Lock ${n}" title="Lock: keep this weight fixed while others rebalance">${lockIcon}</button>
      </div>`).join('');

    /* Results list */
    const list = $('#opts');
    list.innerHTML = Object.values(opts).map(o => `<li class="res" data-code="${o.code}">
        <span class="res__code">${o.code}</span>
        <div class="res__name">${esc(o.name)}<span class="res__move"></span></div>
        <div class="res__score"><b>–</b><span></span></div>
        <div class="res__bar">${CRIT.map(([k, n, c]) => `<i data-k="${k}" style="background:${c}" tabindex="0"></i>`).join('')}</div>
      </li>`).join('');
    $$('.res').forEach(li => { const o = opts[li.dataset.code]; $$('.res__bar i', li).forEach(seg => {
      const k = seg.dataset.k, n = CRIT.find(c => c[0] === k)[1];
      seg.addEventListener('mouseenter', e => showTip(`<b>${o.code}, ${n}: ${o.s[k]}/5</b>Adds ${(o.s[k] * w[k] / 100).toFixed(2)} at a weight of ${w[k]} pts<br>${esc(o.why[k])}`, e));
      seg.addEventListener('mousemove', moveTip); seg.addEventListener('mouseleave', hideTip);
      seg.addEventListener('focus', () => { const b = seg.getBoundingClientRect(); showTip(`<b>${o.code}, ${n}: ${o.s[k]}/5</b>Adds ${(o.s[k] * w[k] / 100).toFixed(2)} at a weight of ${w[k]} pts<br>${esc(o.why[k])}`, { clientX: b.left, clientY: b.bottom }); });
      seg.addEventListener('blur', hideTip);
    }); });

    const flipPoint = (k, leader) => {
      if (locked.has(k)) return { locked: true };
      let best = null;
      for (let v = 0; v <= 100; v++) {
        const ww = apply(w, k, v, locked);
        if (ww[k] !== v) continue;
        if (ranking(ww)[0].code !== leader && (best === null || Math.abs(v - w[k]) < Math.abs(best.v - w[k]))) best = { v, to: ranking(ww)[0].code };
      }
      return best;
    };

    const render = (changed) => {
      // Distribution bar and handles
      let cum = 0;
      CRIT.forEach(([k], i) => {
        const seg = dist.querySelector(`[data-k="${k}"]`);
        seg.style.flex = `0 0 ${w[k]}%`; seg.querySelector('b').textContent = w[k];
        seg.classList.toggle('narrow', w[k] < 13); seg.classList.toggle('tiny', w[k] < 5);
        cum += w[k];
        if (i < CRIT.length - 1) {
          const h = dist.querySelector(`.dist__h[data-i="${i}"]`), a = CRIT[i], b = CRIT[i + 1];
          h.style.left = cum + '%';
          const dis = locked.has(a[0]) || locked.has(b[0]);
          h.disabled = dis; h.style.cursor = dis ? 'not-allowed' : '';
          h.setAttribute('aria-label', `Divider between ${a[1]} and ${b[1]}`);
          h.setAttribute('aria-valuenow', w[a[0]]); h.setAttribute('aria-valuetext', `${a[1]} ${w[a[0]]} points, ${b[1]} ${w[b[0]]} points`);
          h.querySelector('.dist__readout').textContent = `${w[a[0]]} | ${w[b[0]]}`;
        }
      });
      // Rows
      CRIT.forEach(([k]) => {
        const r = rows.querySelector(`[data-k="${k}"]`), inp = r.querySelector('input');
        if (document.activeElement !== inp) inp.value = w[k];
        if (changed && changed !== k && !locked.has(k) && !reduce) { inp.classList.remove('flash'); void inp.offsetWidth; inp.classList.add('flash'); }
        r.querySelector('.arow__share i').style.width = Math.min(100, w[k] * 2) + '%';
        r.querySelector('[data-step="-1"]').disabled = locked.has(k) || w[k] <= 0;
        r.querySelector('[data-step="1"]').disabled = locked.has(k) || w[k] >= 100;
        inp.disabled = locked.has(k);
        r.classList.toggle('is-locked', locked.has(k));
        r.querySelector('.lock').setAttribute('aria-pressed', locked.has(k));
      });
      $('#alloc-total').innerHTML = `<b>${keys.reduce((a, k) => a + w[k], 0)}</b> of 100 points${locked.size ? `, ${locked.size} locked` : ''}`;
      $$('.presets button').forEach(b => b.setAttribute('aria-pressed', keys.every(k => PRESETS[b.dataset.preset][k] === w[k])));

      // Ranking with a FLIP reorder animation
      const rk = ranking(w);
      const before = new Map($$('.res', list).map(li => [li, li.getBoundingClientRect().top]));
      rk.forEach((r, i) => {
        const li = list.querySelector(`[data-code="${r.code}"]`), o = opts[r.code];
        list.appendChild(li);
        li.classList.toggle('lead', i === 0);
        li.querySelector('.res__score b').textContent = r.v.toFixed(2);
        const bv = score(base, o), d = r.v - bv;
        const sp = li.querySelector('.res__score span');
        sp.textContent = Math.abs(d) < 0.005 ? 'base case' : `${d > 0 ? '+' : '−'}${Math.abs(d).toFixed(2)} vs base`;
        sp.className = d > 0.005 ? 'pos' : '';
        const mv = baseRank.findIndex(b => b.code === r.code) - i, m = li.querySelector('.res__move');
        m.textContent = mv > 0 ? `up ${mv} from base` : mv < 0 ? `down ${-mv} from base` : '';
        m.className = 'res__move' + (mv > 0 ? ' up' : '');
        $$('.res__bar i', li).forEach(seg => { seg.style.flex = `0 0 ${o.s[seg.dataset.k] * w[seg.dataset.k] / 5}%`; });
      });
      if (!reduce) $$('.res', list).forEach(li => {
        const dy = before.get(li) - li.getBoundingClientRect().top;
        if (dy) li.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], { duration: 450, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' });
      });

      // What would flip the ranking?
      const lead = rk[0], second = rk[1];
      const items = CRIT.map(([k, n]) => {
        const f = flipPoint(k, lead.code);
        if (f && f.locked) return `<li>${n}<span class="never">locked</span></li>`;
        return `<li>${n}<span class="${f ? '' : 'never'}">${f ? `at ${f.v} pts, ${f.to} moves to first (now ${w[k]})` : `never changes the leader`}</span></li>`;
      }).join('');
      $('#flip').innerHTML = `<p><b>${lead.code} leads ${second.code} by ${(lead.v - second.v).toFixed(2)} points.</b> Moving one criterion while the others rebalance:</p><ul>${items}</ul>`;
    };

    const set = (k, v) => { if (locked.has(k)) return; Object.assign(w, apply(w, k, v, locked)); render(k); };

    rows.addEventListener('click', e => {
      const r = e.target.closest('.arow'); if (!r) return; const k = r.dataset.k;
      const step = e.target.closest('[data-step]');
      if (step) { set(k, w[k] + (+step.dataset.step) * (e.shiftKey ? 5 : 1)); return; }
      if (e.target.closest('.lock')) {
        if (locked.has(k)) locked.delete(k);
        else if (locked.size < keys.length - 2) locked.add(k);
        render();
      }
    });
    rows.addEventListener('change', e => { if (e.target.matches('input')) { const v = parseInt(e.target.value, 10); set(e.target.dataset.k, isNaN(v) ? w[e.target.dataset.k] : v); e.target.value = w[e.target.dataset.k]; } });
    rows.addEventListener('keydown', e => {
      if (!e.target.matches('input')) return; const k = e.target.dataset.k;
      if (e.key === 'Enter') { e.target.blur(); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); set(k, w[k] + (e.key === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? 5 : 1)); e.target.value = w[k]; }
    });
    $$('.presets button').forEach(b => b.addEventListener('click', () => { locked.clear(); Object.assign(w, PRESETS[b.dataset.preset]); render(); }));

    // Dragging a divider moves points between its two neighbours only.
    const pair = i => [CRIT[i][0], CRIT[i + 1][0]];
    const moveDivider = (i, newA) => {
      const [a, b] = pair(i); if (locked.has(a) || locked.has(b)) return;
      const tot = w[a] + w[b]; newA = Math.max(0, Math.min(tot, Math.round(newA)));
      if (newA === w[a]) return; w[a] = newA; w[b] = tot - newA; render();
    };
    $$('.dist__h', dist).forEach(h => {
      const i = +h.dataset.i;
      h.addEventListener('pointerdown', e => {
        if (h.disabled) return; e.preventDefault(); h.setPointerCapture(e.pointerId); h.classList.add('is-active'); dist.classList.add('is-dragging');
        const rect = dist.getBoundingClientRect();
        const startCum = keys.slice(0, i).reduce((s, k) => s + w[k], 0);
        const mv = ev => moveDivider(i, (ev.clientX - rect.left) / rect.width * 100 - startCum);
        const up = () => { h.classList.remove('is-active'); dist.classList.remove('is-dragging'); h.removeEventListener('pointermove', mv); h.removeEventListener('pointerup', up); h.removeEventListener('pointercancel', up); };
        h.addEventListener('pointermove', mv); h.addEventListener('pointerup', up); h.addEventListener('pointercancel', up);
      });
      h.addEventListener('keydown', e => {
        const [a] = pair(i), st = e.shiftKey ? 5 : 1;
        const map = { ArrowLeft: -st, ArrowDown: -st, ArrowRight: st, ArrowUp: st };
        if (map[e.key]) { e.preventDefault(); moveDivider(i, w[a] + map[e.key]); }
        if (e.key === 'Home') { e.preventDefault(); moveDivider(i, 0); }
        if (e.key === 'End') { e.preventDefault(); moveDivider(i, 100); }
      });
    });
    render();
  })();

  /* Database explorer */
  (function database() {
    let filter = 'ALL', sortKey = 'launch_date', dir = -1, q = '';
    const tbody = $('#db tbody');
    const cell = v => v == null || v === '' ? '<span class="null">–</span>' : esc(v);
    const draw = () => {
      const needle = q.trim().toLowerCase();
      const rows = inst.filter(r => (filter === 'ALL' || r.product_family === filter) &&
        (!needle || [r.instrument, r.issuer, r.networks, r.platform, r.domicile, r.structure, r.notes].join(' ').toLowerCase().includes(needle)))
        .sort((a, b) => { const x = a[sortKey], y = b[sortKey]; if (x == null) return 1; if (y == null) return -1; return (typeof x === 'number' ? x - y : String(x).localeCompare(String(y))) * dir; });
      tbody.innerHTML = rows.length ? rows.map(r => `<tr><td class="name">${esc(r.instrument)}<small>${esc(r.issuer)}${r.notes ? '. ' + esc(r.notes.length > 120 ? r.notes.slice(0, 118) + '…' : r.notes) : ''}</small></td>
        <td class="mono">${cell(r.launch_date)}</td><td class="mono">${cell(r.domicile)}</td><td>${esc(L(r.structure))}</td>
        <td>${cell(r.networks)}</td><td class="mono r">${r.size_eur_m == null ? cell(null) : fmt(r.size_eur_m, r.size_eur_m < 100 ? 1 : 0) + (r.size_scope === 'WHOLE_FUND' ? '<small class="muted"> whole fund</small>' : '')}</td>
        <td><a class="v-${r.verified}" href="${esc(r.source_url)}" rel="noopener" target="_blank">${esc(r.verified)}</a></td></tr>`).join('')
        : `<tr><td colspan="7" class="muted" style="padding:28px 0">No rows match “${esc(q)}”. Try an issuer name, a ledger such as Ethereum, or a country code such as LU.</td></tr>`;
      $('#count').textContent = `${rows.length} of ${inst.length} rows`;
    };
    $$('.tabs button').forEach(b => b.addEventListener('click', () => { filter = b.dataset.f; $$('.tabs button').forEach(x => x.setAttribute('aria-selected', x === b)); draw(); }));
    $('#q').addEventListener('input', e => { q = e.target.value; draw(); });
    $$('#db th').forEach(th => th.querySelector('button').addEventListener('click', () => {
      const k = th.dataset.s; dir = sortKey === k ? -dir : (k === 'launch_date' || k === 'size_eur_m' ? -1 : 1); sortKey = k;
      $$('#db th').forEach(x => x.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir === 1 ? 'ascending' : 'descending'); draw();
    }));
    draw();
  })();

  /* Method line */
  const dq = Q('08_data_quality');
  $('#dq').textContent = `Key fields are ${dq.find(r => r.product_family === 'FUND').completeness_pct}% complete for funds and ${dq.find(r => r.product_family === 'BOND').completeness_pct}% for bonds. Data generated ${D.generated}.`;

  /* Motion: reveals, bars, count-up, navigation */
  const countUp = el => {
    if (reduce) return;
    const end = +el.dataset.count, d = +el.dataset.d, small = el.querySelector('small').outerHTML, t0 = performance.now();
    const step = t => { const p = Math.min(1, (t - t0) / 900), e = 1 - Math.pow(1 - p, 3); el.innerHTML = fmt(end * e, d) + small; if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  const io = new IntersectionObserver(entries => entries.forEach(en => {
    if (!en.isIntersecting) return;
    const el = en.target; el.classList.add('in'); el.classList.remove('pending'); revealed.add(el);
    $$('[data-count]', el).forEach(countUp);
    if (el.id === 'road') el.querySelector('.road__line i').parentElement.style.setProperty('--p', 1);
    io.unobserve(el);
  }), { threshold: 0.15, rootMargin: '0px 0px -5% 0px' });
  $$('.reveal, figure.chart, #road').forEach(el => io.observe(el));
  requestAnimationFrame(() => $('.hero__q').classList.add('in'));

  const links = $$('.rail__list a'), secs = links.map(a => $(a.getAttribute('href')));
  const bar = $('.rail__progress');
  const onScroll = () => {
    const h = document.documentElement; bar.style.setProperty('--p', (h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)).toFixed(4));
    let cur = 0; secs.forEach((s, i) => { if (s && s.getBoundingClientRect().top < innerHeight * 0.4) cur = i; });
    links.forEach((a, i) => a.classList.toggle('is-active', i === cur));
  };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
})();
