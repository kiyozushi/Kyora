// Canvas Studio is loaded before Home; actor requests begin in home.js.
const gallery = document.querySelector('#gallery');
const preview = document.querySelector('#preview img');
const axes = [...document.querySelectorAll('.axis input')];
const autoTint = document.querySelector('#auto');
const picker = document.querySelector('#picker');
let currentArt;
let activePalette;
let galleryKey;

function importURL(key) {
  return `moz-newtab-wallpaper://kairo/background${key.slice(6)}.jpg?v=${wallpaper.library[key]}`;
}

function drawGallery() {
  const signature = JSON.stringify(wallpaper.library);
  if (signature !== galleryKey) {
    galleryKey = signature;
    gallery.replaceChildren();
    for (const option of [...landscape.options]) {
      if (option.value.startsWith('custom')) option.remove();
    }
    for (const key of Object.keys(wallpaper.library)) {
      landscape.add(new Option(`Import ${Number(key.slice(6)) + 1}`, key));
    }
    for (const option of [...landscape.options].slice(1)) {
      const key = option.value;
      const tile = document.createElement('button');
      tile.type = 'button';
      tile.value = key;
      const img = new Image();
      img.alt = '';
      img.loading = 'lazy';
      img.dataset.url = key.startsWith('custom') ? importURL(key)
        : new URL(`tile-${key.toLowerCase()}.webp`, resources).href;
      const label = document.createElement('span');
      label.textContent = option.text;
      tile.append(img, label);
      tile.onclick = () => {
        landscape.value = key;
        landscape.dispatchEvent(new Event('change'));
      };
      gallery.append(tile);
    }
  }
  landscape.value = wallpaper.choice;
  if (!landscape.value) landscape.value = 'theme';
  currentArt = landscape.value === 'theme' ? document.documentElement.dataset.theme : landscape.value;
  reset.hidden = !Object.hasOwn(wallpaper.library, currentArt);
  for (const button of gallery.children) {
    button.setAttribute('aria-pressed', String(button.value === currentArt));
    const img = button.firstElementChild;
    if (gallery.closest('dialog').open && !img.src) img.src = img.dataset.url;
  }
}

function frameImage(image, [x,y,zoom]) {
  image.style.objectPosition = image.style.transformOrigin = `${x}% ${y}%`;
  image.style.transform = `scale(${zoom / 100})`;
}

function showFrame(frame) {
  axes.forEach((axis,i) => {
    axis.value = frame[i];
    axis.nextElementSibling.value = `${frame[i]}%`;
  });
  frameImage(scene, frame);
  frameImage(preview, frame);
}

async function saveStudio(action, data) {
  try {
    await canvasRequest(action, data);
  } catch {
    statusLine.textContent = 'Could not save Studio settings.';
    syncWallpaper();
  }
}

for (const axis of axes) {
  axis.oninput = () => showFrame(axes.map(el => el.valueAsNumber));
  axis.onchange = () => saveStudio('frame', {key: currentArt, frame: axes.map(el => el.valueAsNumber)});
}
document.querySelector('#recenter').onclick = () => {
  showFrame([50,50,100]);
  axes[0].onchange();
};

function applyTint() {
  const root = document.documentElement;
  const {accent, tint} = wallpaper;
  autoTint.checked = tint === 'auto';
  root.dataset.automatic = String(autoTint.checked);
  picker.value = accent || activePalette.accent;
  for (const [key, value] of Object.entries(activePalette)) {
    root.style.setProperty(`--${key}`, value);
  }
  if (accent) {
    root.style.setProperty('--accent', accent);
    root.style.setProperty('--accent2', `color-mix(in srgb, ${accent} 55%, white)`);
    root.style.setProperty('--surface', `color-mix(in srgb, #0d0d14 91%, ${accent})`);
    root.style.setProperty('--line', `color-mix(in srgb, #171722 74%, ${accent})`);
  }
}
autoTint.onchange = () => saveStudio('tint', {tint: autoTint.checked ? 'auto' : 'preset'});
picker.onchange = () => saveStudio('tint', {tint: picker.value});
document.querySelector('#original').onclick = () => saveStudio('tint', {tint:'preset'});

// Paper's colour heuristic: favour saturated, frequently occurring samples.
function sampleSeed(bitmap) {
  const canvas = document.createElement('canvas');
  canvas.width = 100;
  canvas.height = 60;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(bitmap, 0, 0, 100, 60);
  const pixels = ctx.getImageData(0, 0, 100, 60).data;
  const bins = new Map();
  let best = 0, seed = '#a78bfa';
  for (let i=0; i<pixels.length; i+=4) {
    if (pixels[i+3] < 180) continue;
    const rgb = Array.from(pixels.subarray(i,i+3), v => Math.min(255, Math.round(v/16)*16));
    const key = '#' + rgb.map(n => n.toString(16).padStart(2,'0')).join('');
    const count = (bins.get(key) || 0) + 1;
    bins.set(key, count);
    const score = (Math.max(...rgb) - Math.min(...rgb)) ** 2 * Math.sqrt(count);
    if (score > best) { best = score; seed = key; }
  }
  return seed;
}
