// The page only draws. Every number and every verdict comes from Python, through /api/search.
const $ = id => document.getElementById(id);
const money = n => '$' + Math.round(n).toLocaleString('en-US');
const safe = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const picked = name => [...document.querySelectorAll(`input[name=${name}]:checked`)].map(x => x.value).join(',');
const HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5 15.6 2.5 12 2.5 8.4c0-2.8 2.2-4.9 4.8-4.9 1.9 0 3.700 1 4.700 2.900 1-1.900 2.800-2.900 4.700-2.900 2.600 0 4.800 2.100 4.800 4.900 0 3.600-2.500 7.200-9.500 12.100z"/></svg>';
let data = null, onlySaved = false, request = 0;

function salary() { return Math.min(1e6, Number($('salary').value.replace(/\D/g, '')) || 0); }

async function search() {
  const mine = ++request;
  const query = new URLSearchParams({
    salary: salary(), savings: $('savings').value, food: $('food').value, transport: $('transport').value,
    other: $('other').value, saved: $('saved').value,
    beds: picked('beds'), wants: picked('wants'), areas: picked('areas'),
  });
  const reply = await fetch('/api/search?' + query);
  const answer = await reply.json();
  if (mine !== request) return;            // a newer search has started
  data = answer;
  drawBudget();
  drawHomes();
}

function drawBudget() {
  const b = data.budget;
  $('target').textContent = money(b.target_rent);
  $('most').textContent = money(b.max_rent);
  $('savings-out').textContent = `${money(b.savings)} (${$('savings').value}%)`;
  const left = Math.max(0, b.spending);
  const parts = [['Rent target', b.target_rent, '#1c4a62'], ['Bills and utilities', b.take_home - b.target_rent - b.savings - b.spending, '#8fa9b6'],
                 ['Savings', b.savings, '#f5b63f'], ['Spending money', left, '#d8432a']];
  const total = parts.reduce((sum, p) => sum + p[1], 0) || 1;
  $('split').innerHTML = parts.map(p => `<i style="width:${p[1] / total * 100}%;background:${p[2]}"></i>`).join('');
  $('split').setAttribute('aria-label', parts.map(p => `${p[0]} ${money(p[1])}`).join(', '));
  $('legend').innerHTML = `<li>Take-home pay<b>${money(b.take_home)} a month</b></li>` +
    parts.map(p => `<li><i style="background:${p[2]}"></i>${p[0]}<b>${money(p[1])}</b></li>`).join('');
  if (!$('areas').querySelector('input')) {
    $('areas').insertAdjacentHTML('beforeend', data.areas.map(a =>
      `<label><input type="checkbox" name="areas" value="${safe(a)}"><span>${safe(a)}</span></label>`).join(''));
  }
}

const size = x => `${x.beds ? x.beds + ' bed' : 'Studio'} · ${x.sqft.toLocaleString('en-US')} sq ft · ${safe(x.city)}`;

function drawHomes() {
  const shown = data.homes.filter(h => !onlySaved || h.saved);
  const fits = data.homes.filter(h => ['great', 'good', 'stretch'].includes(h.fit)).length;
  $('saved-count').textContent = data.homes.filter(h => h.saved).length;
  $('headline').textContent = onlySaved ? 'Your saved homes' : fits ? `${fits} ${fits === 1 ? 'home fits' : 'homes fit'} your salary` : 'No homes fit this salary yet';
  $('sub').textContent = onlySaved ? 'Prices and fit update with your budget.' : `Ranked for ${money(salary())} a year, with every bill counted.`;
  $('homes').innerHTML = shown.map(h => {
    const x = h.listing;
    const line = h.fit === 'scam' ? h.reasons[0][1] : h.fit === 'over' ? `Needs about ${money(h.salary_needed)} a year` : `You would keep ${money(h.left)} a month`;
    return `<article class="${h.fit}"><button class="open" data-id="${safe(x.id)}">
      <div class="pic"><img src="photos/${safe(x.photo)}" alt="${safe(x.title)}" loading="lazy"><span class="tag">${h.label}</span>
      ${h.score && h.fit !== 'over' ? `<span class="match"><b>${h.score}</b> match</span>` : ''}</div>
      <div class="price"><b>${money(x.rent)}</b>a month${h.drop ? `<em>Down ${money(h.drop)}</em>` : ''}</div>
      <div class="title">${safe(x.title)}</div><div class="facts">${size(x)}</div><div class="keep">${safe(line)}</div></button>
      <button class="heart" data-save="${safe(x.id)}" aria-pressed="${h.saved}" aria-label="Save ${safe(x.title)}">${HEART}</button></article>`;
  }).join('') || `<p class="empty">${onlySaved ? 'Tap a heart to save a home here.' : 'Nothing matches. Try another bedroom count.'}</p>`;
}

function openHome(id) {
  const h = data.homes.find(m => m.listing.id === id);
  if (!h) return;
  const x = h.listing, b = data.budget, parking = h.monthly - x.rent - (x.utilities_included ? 0 : x.utilities);
  const photos = [x.photo, ...x.more_photos.split(' ').filter(Boolean)];
  const most = { budget: 55, area: 20, transit: 10, wants: 15 }, names = { budget: 'Budget', area: 'Area', transit: 'Transit', wants: 'Must-haves' };
  const months = h.months_to_save;
  $('detail').innerHTML = `<button class="close" aria-label="Close">×</button>
    <div class="gallery ${photos.length < 3 ? 'one' : ''}">${(photos.length < 3 ? photos.slice(0, 1) : photos.slice(0, 3)).map(p => `<img src="photos/${safe(p)}" alt="">`).join('')}</div>
    <div class="body"><div>
      <span class="badge ${h.fit}">${h.label}${h.score && h.fit !== 'over' ? `, ${h.score} match` : ''}</span>
      <h2>${safe(x.title)}</h2><div class="facts">${size(x)} · ${x.baths} bath</div>
      <p>${safe(x.about)}</p>
      <h3>${h.fit === 'scam' ? 'Why this looks fake' : 'Why you are seeing this'}</h3>
      <ul class="why">${h.reasons.map(r => `<li class="${r[0]}">${safe(r[1])}</li>`).join('')}</ul>
      ${h.fit === 'scam' ? '' : `<h3>How the match adds up</h3><div class="score">${Object.keys(most).map(k =>
        `<span>${names[k]}</span><div><i style="width:${h.points[k] / most[k] * 100}%"></i></div><span>${h.points[k]} of ${most[k]}</span>`).join('')}</div>`}
    </div><div>${h.fit === 'scam' ? '<div class="box"><h3>Do not send money</h3><p>See a place in person, and confirm who owns it, before you pay anything.</p></div>' : `
      <div class="box"><h3>What it really costs each month</h3><dl>
        <dt>Rent</dt><dd>${money(x.rent)}</dd>
        <dt>Utilities and internet</dt><dd>${x.utilities_included ? 'Included' : money(x.utilities)}</dd>
        <dt>Parking (${safe(x.parking.toLowerCase())})</dt><dd>${parking ? money(parking) : 'Free'}</dd>
        <dt class="total">Total</dt><dd class="total">${money(h.monthly)}</dd>
        <dt>Left after your other bills</dt><dd>${money(Math.max(0, h.left))}</dd></dl></div>
      <div class="box"><h3>Cash to move in</h3><div class="big">${money(h.move_in)}</div>
        <p>${money(x.rent)} first month, ${money(x.deposit)} deposit and ${money(x.fee)} fee${x.special ? `, less ${money(x.special)} off` : ''}.</p>
        ${months > 0 && months <= 24 ? `<div class="months">${'<i></i>'.repeat(months)}</div>` : ''}
        <p><b>${months === null ? 'Set a savings amount to see when you could move.' : months ? `Ready in ${months} ${months === 1 ? 'month' : 'months'}, saving ${money(b.savings)} a month` : 'You have enough saved now'}</b></p></div>
      <div class="box"><h3>Salary this home needs</h3><div class="big">${money(h.salary_needed)}</div>
        <p>${salary() >= h.salary_needed ? `You are ${money(salary() - h.salary_needed)} above it.` : `You are ${money(h.salary_needed - salary())} short.`}</p></div>`}
    </div></div>`;
  $('detail').showModal();
  $('detail').scrollTop = 0;
}

async function save(id) {
  const home = data.homes.find(h => h.listing.id === id), saved = !home.saved;
  const reply = await fetch('/api/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, saved }) });
  if (reply.ok) { home.saved = saved; drawHomes(); }
}

$('homes').addEventListener('click', e => {
  const heart = e.target.closest('[data-save]'), open = e.target.closest('[data-id]');
  if (heart) save(heart.dataset.save); else if (open) openHome(open.dataset.id);
});
$('detail').addEventListener('click', e => { if (e.target === $('detail') || e.target.closest('.close')) $('detail').close(); });
for (const [id, value] of [['tab-all', false], ['tab-saved', true]]) {
  $(id).addEventListener('click', () => {
    onlySaved = value;
    $('tab-all').setAttribute('aria-pressed', !value);
    $('tab-saved').setAttribute('aria-pressed', value);
    drawHomes();
  });
}
let timer;
const later = () => { clearTimeout(timer); timer = setTimeout(search, 120); };
$('salary-slide').addEventListener('input', () => { $('salary').value = Number($('salary-slide').value).toLocaleString('en-US'); });
$('salary').addEventListener('input', () => { $('salary-slide').value = salary(); $('salary').value = salary().toLocaleString('en-US'); });
$('budget').addEventListener('input', later);
$('budget').addEventListener('submit', e => e.preventDefault());
search();
