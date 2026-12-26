function clock() {
  const now = new Date();
  document.querySelector('time').textContent = now.toLocaleTimeString('en-GB', {hour:'2-digit', minute:'2-digit'});
  document.querySelector('#date').textContent = now.toLocaleDateString('en-GB', {weekday:'long', day:'numeric', month:'long'});
}
clock();
setInterval(clock, 15000);

const scene = document.querySelector('#scene');
const input = document.querySelector('#wallpaper');
const statusLine = document.querySelector('#status');
const reset = document.querySelector('#reset');
const dusk = scene.getAttribute('src');
const pending = new Map();
let requestId = 0;

function wallpaperRequest(action, image = null) {
  return new Promise((resolve, reject) => {
    const id = ++requestId;

    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error('Wallpaper request timed out'));
    }, 10000);

    pending.set(id, { resolve, reject, timer });

    window.dispatchEvent(new CustomEvent('KairoHomeRequest', {
      detail: { action, image, id }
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

async function restore() {
  const exists = await wallpaperRequest('get');

  scene.src = exists
    ? `moz-newtab-wallpaper://kairo/background.jpg?v=${Date.now()}`
    : dusk;
}

restore().catch(() => {
  statusLine.textContent = 'Wallpaper storage unavailable.';
});

document.querySelector('#studio').onclick = () => {
  document.querySelector('dialog').showModal();
};

reset.onclick = async () => {
  input.disabled = reset.disabled = true;

  try {
    await wallpaperRequest('reset');
    await restore();
    statusLine.textContent = 'Kairo Dusk restored.';
  } catch {
    statusLine.textContent = 'Unable to reset wallpaper.';
  } finally {
    input.disabled = reset.disabled = false;
  }
};

input.onchange = async () => {
  const file = input.files[0];
  if (!file) return;

  input.value = '';

  if (file.size > 12 * 1024 ** 2 ||
      !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    statusLine.textContent = 'Choose a PNG, JPEG or WebP up to 12 MiB.';
    return;
  }

  input.disabled = reset.disabled = true;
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

    await wallpaperRequest('save', data);
    await restore();

    statusLine.textContent = 'Background saved locally.';
  } catch {
    statusLine.textContent = 'Could not save wallpaper.';
  } finally {
    bitmap?.close();
    input.disabled = reset.disabled = false;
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

// Refresh preloaded and previously hidden tabs.
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    syncWallpaper();
  }
});

window.addEventListener('pageshow', event => {
  if (event.persisted) {
    syncWallpaper();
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
