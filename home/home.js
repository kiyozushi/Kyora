function clock() {
  const now = new Date();
  document.querySelector('time').textContent = now.toLocaleTimeString('en-GB', {hour:'2-digit', minute:'2-digit'});
  document.querySelector('#preview span').textContent = document.querySelector('time').textContent;
  document.querySelector('#date').textContent = now.toLocaleDateString('en-GB', {weekday:'long', day:'numeric', month:'long'});
}
clock();
setInterval(clock, 15000);

let scene = document.querySelector('#scene');
const input = document.querySelector('#wallpaper');
const statusLine = document.querySelector('#status');
const reset = document.querySelector('#reset');
const landscape = document.querySelector('#landscape');
const resources = new URL('.', document.currentScript.src);
let wallpaper;
let requestedURL;
let wallpaperRevision = 0;
const pending = new Map();
let requestId = 0;

function canvasRequest(action, payload = {}) {
  return new Promise((resolve, reject) => {
    const id = ++requestId;

    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error('Canvas request timed out'));
    }, 10000);

    pending.set(id, { resolve, reject, timer });

    window.dispatchEvent(new CustomEvent('KairoHomeRequest', {
      detail: { ...payload, action, id }
    }));
  });
}

window.addEventListener('KairoHomeResponse', event => {
  const { id, ok, value, error } = event.detail;
  const request = pending.get(id);

  if (!request) return;

  clearTimeout(request.timer);
  pending.delete(id);

  if (ok) request.resolve(value);
  else request.reject(new Error(error));
});

const presets = document.querySelector('#presets');
const themeStatus = document.querySelector('#theme-status');
let themeRevision = 0;

function buildPresets(palettes) {
  for (const [name, colors] of Object.entries(palettes)) {
    const label = document.createElement('label');
    const radio = document.createElement('input');
    radio.type = 'radio';
    radio.name = 'theme';
    radio.value = name;
    const preview = document.createElement('span');
    preview.className = 'swatch';
    preview.setAttribute('aria-hidden', 'true');
    for (const [key, color] of Object.entries(colors)) {
      label.style.setProperty(`--sample-${key}`, color);
    }
    label.append(radio, name, preview);
    presets.append(label);
    landscape.add(new Option(name, name));
  }

}

async function syncTheme(theme) {
  // Ignore replies superseded by a newer selection or pref notification.
  const revision = ++themeRevision;
  const root = document.documentElement;
  try {
    const { palettes, selected } = await (theme
      ? canvasRequest('setTheme', { theme })
      : canvasRequest('getTheme'));
    if (revision !== themeRevision) return;
    if (!presets.childElementCount) buildPresets(palettes);
    for (const [key, color] of Object.entries(palettes[selected])) {
      root.style.setProperty(`--${key}`, color);
    }
    activePalette = palettes[selected];
    root.dataset.theme = selected;
    if (wallpaper?.tint === 'auto') syncWallpaper();
    paintWallpaper();
    themeStatus.textContent = '';
  } catch {
    if (revision !== themeRevision) return;
    themeStatus.textContent = 'Could not load or save this theme.';
  }
  for (const radio of presets.querySelectorAll('input')) {
    radio.checked = radio.value === root.dataset.theme;
  }
}

presets.addEventListener('change', event => syncTheme(event.target.value));
window.addEventListener('KairoThemeChanged', () => syncTheme());
syncTheme();

// Only expose the selected image, and only after its pixels are ready.
async function paintWallpaper() {
  const theme = document.documentElement.dataset.theme;
  if (!theme || !wallpaper) return;
  drawGallery();
  applyTint();
  const name = currentArt;
  const frame = wallpaper.frames[name] || [50,50,100];
  showFrame(frame);
  const url = name.startsWith('custom') ? importURL(name)
    : new URL(`${name.toLowerCase()}.webp`, resources).href;
  if (requestedURL === url) return;
  requestedURL = url;
  if (scene.src === url) return;
  const next = new Image();
  next.alt = '';
  next.id = 'scene';
  next.src = url;
  try {
    await next.decode();
    if (requestedURL !== url || scene.src === url) return;
    frameImage(next, wallpaper.frames[currentArt] || [50,50,100]);
    scene.replaceWith(next);
    if (gallery.closest('dialog').open) preview.src = url;
    scene = next;
    if (document.hidden) canvasRequest('ready').catch(() => {});
  } catch {
    if (requestedURL !== url) return;
    requestedURL = null;
    statusLine.textContent = 'Could not load this wallpaper.';
  }
}

async function restore() {
  const revision = ++wallpaperRevision;
  const state = await canvasRequest('get');
  if (revision !== wallpaperRevision) return;
  wallpaper = state;
  await paintWallpaper();
}

landscape.onchange = async () => {
  try {
    statusLine.textContent = '';
    await canvasRequest('choose', { choice: landscape.value });
  } catch {
    statusLine.textContent = 'Unable to save wallpaper selection.';
  }
  syncWallpaper();
};

restore().catch(() => {
  statusLine.textContent = 'Wallpaper storage unavailable.';
});

document.querySelector('#studio').onclick = () => {
  document.querySelector('dialog').showModal();
  if (wallpaper && activePalette) drawGallery();
  if (scene.src) preview.src = scene.src;
};

reset.onclick = async () => {
  landscape.disabled = input.disabled = reset.disabled = true;

  try {
    await canvasRequest('reset', {choice: currentArt});
    await restore();
    statusLine.textContent = 'Theme wallpaper restored.';
  } catch {
    statusLine.textContent = 'Unable to reset wallpaper.';
  } finally {
    landscape.disabled = input.disabled = reset.disabled = false;
  }
};

input.onchange = async () => {
  const file = input.files[0];
  if (!file) return;

  input.value = '';
  if (Object.keys(wallpaper?.library || {}).length >= 12) {
    statusLine.textContent = 'Library full. Remove an import before adding another.';
    return;
  }

  if (file.size > 12 * 1024 ** 2 ||
      !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    statusLine.textContent = 'Choose a PNG, JPEG or WebP up to 12 MiB.';
    return;
  }

  landscape.disabled = input.disabled = reset.disabled = true;
  statusLine.textContent = 'Saving wallpaper...';

  let bitmap;

  try {
    bitmap = await createImageBitmap(file);

    const scale = Math.min(
      1, 2560 / Math.max(bitmap.width, bitmap.height)
    );

    const canvas = document.createElement('canvas');

    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));

    canvas.getContext('2d').drawImage(
      bitmap, 0, 0, canvas.width, canvas.height
    );

    const data = canvas.toDataURL('image/jpeg', .86);

    await canvasRequest('save', { image: data, seed: sampleSeed(bitmap) });
    await restore();

    statusLine.textContent = 'Background saved locally.';
  } catch {
    statusLine.textContent = 'Could not save wallpaper.';
  } finally {
    bitmap?.close();
    landscape.disabled = input.disabled = reset.disabled = false;
  }
};

// Live Canvas Studio wallpaper synchronisation.
function syncWallpaper() {
  restore().catch(error => {
    console.warn('Kairo wallpaper sync failed:', error);
  });
}

window.addEventListener(
  'KairoWallpaperChanged',
  syncWallpaper
);

// Live actors update hidden tabs. Only re-query after a back/forward cache restore.
window.addEventListener('pageshow', event => {
  if (event.persisted) {
    syncWallpaper();
    syncTheme();
  }
});

// Kairo Home search
const searchForm = document.querySelector('#search-form');
const searchInput = document.querySelector('#search-input');

let defaultEngine = null;
let privateEngine = false;

function sendSearchMessage(type, data = null) {
  window.dispatchEvent(new CustomEvent('ContentSearchClient', {
    detail: { type, data }
  }));
}

window.addEventListener('ContentSearchService', event => {
  const { type, data } = event.detail;

  if (type === 'Engine') {
    privateEngine = data.isPrivateEngine;
    defaultEngine = data.engine;
  }

  if (type === 'CurrentEngine' && !privateEngine) {
    defaultEngine = data;
  }

  if (type === 'CurrentPrivateEngine' && privateEngine) {
    defaultEngine = data;
  }
});

sendSearchMessage('GetEngine');

searchForm.addEventListener('submit', event => {
  event.preventDefault();

  const query = searchInput.value.trim();
  if (!query) return;

  // Only allow direct HTTP and HTTPS navigation.
  const candidate = /^https?:\/\//i.test(query)
    ? query
    : /^[\w-]+(?:\.[\w-]+)+(?:[/:?#].*)?$/.test(query)
      ? `https://${query}`
      : null;

  if (candidate) {
    try {
      const url = new URL(candidate);

      if (['http:', 'https:'].includes(url.protocol)) {
        window.location.assign(url.href);
        return;
      }
    } catch {
      // Treat invalid addresses as search terms.
    }
  }

  if (!defaultEngine?.name) {
    sendSearchMessage('GetEngine');
    console.warn('Kairo search engine is not ready.');
    return;
  }

  sendSearchMessage('Search', {
    engineName: defaultEngine.name,
    searchString: query,
    healthReportKey: 'about_newtab',
    originalEvent: {
      shiftKey: false,
      ctrlKey: false,
      metaKey: false,
      altKey: false,
      button: 0
    }
  });
});
