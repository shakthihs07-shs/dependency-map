const $ = id => document.getElementById(id);
const NAMES = {hospital: 'Hospital sites', energy: 'Energy grid operators', bank: 'Banks', insurance: 'Insurers', university: 'Universities'};
const LOST = ['email', 'their website', 'email or their website'];
const n = x => x.toLocaleString('en-GB');
const few = x => x < 0 ? '1 or 2' : n(x);
const svg = (tag, attrs) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e };
const text = (tag, value) => { const e = document.createElement(tag); e.textContent = value; return e };

// Flat map: at 51 degrees north a degree of longitude is about 0.63 of a degree of latitude.
const x = lon => (lon - 5.6) * 62.9, y = lat => (55.2 - lat) * 100, r = count => Math.sqrt(count) * 2.1;

function bar(tag, name, count, of, label) {
  const e = text(tag, ''), line = svg('svg', {'aria-hidden': true});
  e.className = 'bar';
  line.append(svg('rect', {class: 'track', width: '100%', height: 8, rx: 4}), svg('rect', {class: 'fill', width: 100 * count / of + '%', height: 8, rx: 4}));
  e.append(text('span', name), text('b', label), line);
  return e;
}

function tip(event, words) {
  const t = $('tip'), at = event.target.getBoundingClientRect();
  t.textContent = words; t.hidden = false;
  t.style.transform = `translate(${Math.max(8, Math.min(at.x + at.width / 2 + 12, innerWidth - t.offsetWidth - 8))}px,${Math.max(8, at.y - t.offsetHeight - 4)}px)`;
}

fetch('data.json').then(a => { if (!a.ok) throw a.status; return a.json() }).then(data => {
  const everyone = Object.values(data.totals).reduce((a, b) => a + b), picker = $('provider');
  const sum = (name, service) => Object.values(data.providers[name].sectors).reduce((a, v) => a + v[service], 0);
  $('scope').textContent = `${n(everyone)} German hospital sites, energy grid operators, banks, insurers and universities, checked through public internet records on 29 December 2026.`;
  for (const name in data.providers) picker.append(new Option(name));

  const map = $('map');
  map.setAttribute('viewBox', '0 0 620 810');
  for (const s of data.shapes) map.append(svg('path', {class: 'land', d: 'M' + s.map(p => x(p[0]).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join('L') + 'Z'}));
  const spots = Object.entries(data.regions).sort((a, b) => b[1][2] - a[1][2]).map(([code, [lat, lon, all]]) => {
    const g = svg('g', {class: 'region', tabindex: 0, role: 'img'}), at = {cx: x(lon), cy: y(lat)};
    const hit = svg('circle', {class: 'hit-dot', ...at});
    g.append(svg('circle', {class: 'all-dot', ...at, r: r(all)}), hit, svg('circle', {class: 'spot', ...at, r: Math.max(14, r(all))}));
    for (const on of ['pointerenter', 'focus']) g.addEventListener(on, e => tip(e, g.getAttribute('aria-label')));
    for (const off of ['pointerleave', 'blur']) g.addEventListener(off, () => $('tip').hidden = true);
    map.append(g);
    return {code, all, g, hit};
  });

  function show() {
    const name = picker.value, p = data.providers[name], service = +document.querySelector('[name=service]:checked').value, total = sum(name, service);
    $('answer').textContent = `If ${name} fails, ${n(total)} of ${n(everyone)} lose ${LOST[service]}. ` +
      (p.beds[service] ? `That includes hospitals with ${n(p.beds[service])} beds, ${Math.round(100 * p.beds[service] / data.beds)}% of the total.` : 'No hospital is affected.');
    $('help').textContent = `What helps if ${name} fails`;
    $('saved').textContent = p.dns[service] ? `With name servers at a second company, ${n(p.dns[service])} of these ${n(total)} would keep ${['email', 'their website', 'email and website'][service]}.` + (p.dns[service] < total ? ` The others also need a second place for ${['email', 'the website', 'email or the website'][service]}.` : '')
      : `A second name server company alone would not help here. These organisations need a second place for ${['email', 'the website', 'email or the website'][service]}.`;
    $('sectors').replaceChildren(...Object.keys(NAMES).map(s => {
      const hit = (p.sectors[s] || [0, 0, 0])[service], of = data.totals[s];
      return bar('div', NAMES[s], hit, of, `${n(hit)} of ${n(of)} (${Math.round(100 * hit / of)}%)`);
    }));
    const top = Object.keys(data.providers).sort((a, b) => sum(b, service) - sum(a, service)).slice(0, 10);
    $('rank').replaceChildren(...top.map(c => {
      const b = bar('button', c, sum(c, service), sum(top[0], service), n(sum(c, service)));
      b.type = 'button'; b.dataset.name = c; b.setAttribute('aria-pressed', c === name);
      return b;
    }));
    for (const s of spots) {
      const hit = (p.regions[s.code] || [0, 0, 0])[service];
      s.hit.setAttribute('r', hit ? r(Math.max(hit, 1.5 * (hit < 0))) : 0);
      s.g.setAttribute('aria-label', `Postcodes ${s.code}: ${few(hit)} of ${s.all} affected`);
      s.count = hit;
    }
    $('rows').replaceChildren(...[...spots].sort((a, b) => a.code - b.code).map(s => {
      const row = document.createElement('tr');
      row.append(text('td', s.code + '…'), text('td', n(s.all)), text('td', few(s.count)));
      return row;
    }));
  }
  $('rank').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    picker.value = b.dataset.name; show();
    $('rank').querySelector('[aria-pressed=true]')?.focus();
  });
  picker.addEventListener('change', show);
  document.querySelectorAll('[name=service]').forEach(i => i.addEventListener('change', show));
  picker.value = 'Microsoft';
  show();
}).catch(() => $('scope').textContent = 'The data could not be loaded. Please reload the page.');
