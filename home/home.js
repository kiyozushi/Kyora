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
const key = 'kairo.home.background';
function restore() {
  try { scene.src = localStorage.getItem(key) || 'dusk.svg'; }
  catch { statusLine.textContent = 'Local storage is unavailable.'; }
}
restore();
window.addEventListener('storage', restore);
document.querySelector('#studio').onclick = () => document.querySelector('dialog').showModal();
reset.onclick = () => {
  try {
    localStorage.removeItem(key);
    restore();
    statusLine.textContent = 'Kairo Dusk restored.';
  } catch { statusLine.textContent = 'Unable to clear local storage.'; }
};
input.onchange = async () => {
  const file = input.files[0];
  if (!file) return;
  input.value = '';
  if (file.size > 12 * 1024 ** 2 || !['image/jpeg','image/png','image/webp'].includes(file.type)) {
    statusLine.textContent = 'Choose a PNG, JPEG or WebP up to 12 MiB.';
    return;
  }
  input.disabled = reset.disabled = true;
  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 2560 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const data = canvas.toDataURL('image/jpeg', .86);
    if (!data.startsWith('data:image/jpeg')) throw Error('Encoding failed');
    localStorage.setItem(key, data);
    restore();
    statusLine.textContent = 'Background saved locally.';
  } catch {
    statusLine.textContent = 'Could not save this image. Try a smaller, valid image.';
  } finally {
    bitmap?.close();
    input.disabled = reset.disabled = false;
  }
};
