// Scoped to browser.xhtml and About. Never apply dynamic CSS to web content.
(() => {
  const root = document.documentElement;
  const pref = 'kairo.canvas.accent';
  const allowed = matchMedia('(forced-colors: none) and (prefers-contrast: no-preference)');
  function update() {
    const accent = Services.prefs.getStringPref(pref, '');
    const use = allowed.matches && !root.hasAttribute('privatebrowsingmode') && /^#[0-9a-f]{6}$/i.test(accent);
    const tokens = {
      accent, accent2: `color-mix(in srgb, ${accent} 55%, white)`,
      surface: `color-mix(in srgb, #0d0d14 91%, ${accent})`,
      line: `color-mix(in srgb, #171722 74%, ${accent})`
    };
    for (const [key,value] of Object.entries(tokens)) {
      if (use) root.style.setProperty(`--kairo-${key}`, value);
      else root.style.removeProperty(`--kairo-${key}`);
    }
  }
  window.addEventListener('DOMContentLoaded', () => {
    update();
    Services.prefs.addObserver(pref, update);
    allowed.addEventListener('change', update);
    window.addEventListener('unload', () => Services.prefs.removeObserver(pref, update), {once:true});
  }, {once:true});
})();
