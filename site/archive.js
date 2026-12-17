const stages = [...document.querySelectorAll('#stages article')];
const links = [...document.querySelectorAll('.strip a')];
const strip = document.querySelector('.strip');
const prev = document.querySelector('#prev');
const next = document.querySelector('#next');
const permalink = document.querySelector('#permalink');
let current = 0;

function showStage(index) {
  current = index;
  stages.forEach((stage, i) => {
    stage.hidden = i !== index;
    if (i === index) links[i].setAttribute('aria-current', 'step');
    else links[i].removeAttribute('aria-current');
  });
  const number = String(index + 1).padStart(2, '0');
  document.querySelector('#counter').textContent = number + ' / 07';
  permalink.href = links[index].hash;
  permalink.textContent = 'Ссылка на этап ' + number;
  prev.disabled = index === 0;
  next.textContent = index === stages.length - 1 ? 'К финалу ↓' : 'Дальше →';
  const active = links[index].getBoundingClientRect();
  strip.scrollLeft += active.left - strip.getBoundingClientRect().left - (strip.clientWidth - active.width) / 2;
}

function goToStage(index) {
  history.pushState(null, '', links[index].hash);
  showStage(index);
  strip.scrollIntoView({block: 'start'});
  links[index].focus({preventScroll: true});
}

function readHash() {
  const index = links.findIndex(link => link.hash === location.hash);
  if (index < 0 && location.hash && location.hash !== '#chain') return;
  showStage(index < 0 ? 0 : index);
  if (index >= 0) strip.scrollIntoView({block: 'start'});
}

links.forEach((link, index) => link.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  goToStage(index);
}));
prev.addEventListener('click', () => goToStage(current - 1));
next.addEventListener('click', () => {
  if (current === stages.length - 1) location.hash = 'end';
  else goToStage(current + 1);
});
document.querySelector('#pager').hidden = false;
showStage(0);
window.addEventListener('hashchange', readHash);
readHash();

const zone = document.querySelector('#zone');
function displayTime() {
  const shift = Number(zone.value) * 3600000;
  for (const time of document.querySelectorAll('time')) {
    const iso = new Date(Date.parse(time.dateTime) + shift).toISOString();
    time.textContent = iso.slice(8, 10) + '.' + iso.slice(5, 7) + ' · ' + iso.slice(11, 19);
  }
}
zone.addEventListener('change', displayTime);
displayTime();

const viewer = document.querySelector('#viewer');
const image = viewer.querySelector('img');
const original = viewer.querySelector('a');
if (viewer.showModal) {
  for (const link of document.querySelectorAll('[data-zoom]')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      image.src = original.href = link.href;
      image.alt = link.querySelector('img')?.alt || link.textContent;
      viewer.showModal();
    });
  }
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
}
