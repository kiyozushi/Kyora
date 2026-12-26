const THEME_PREF = "kairo.canvas.theme";
const WALL_PREF = "kairo.canvas.wallpaper";
const DEFAULT_THEME = "Midnight";
let palettePromise;

async function readThemes() {
  palettePromise ??= fetch("chrome://branding/content/kairo-home/themes.json")
    .then(response => response.json());
  return palettePromise;
}

const SLOTS = Array.from({length: 12}, (_, i) => `custom${i || ""}`);
const FRAME = "kairo.canvas.frame.";
const TINT = "kairo.canvas.tint";
const ACCENT = "kairo.canvas.accent";
const isHex = value => typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value);
let seedsPromise;
const PERSONAL = "kairo.canvas.personal.";
const SECONDARY = "kairo.canvas.secondary.";

function readPersonal(key) {
  const fallback = {
    name: `Import ${Number(key.slice(6)) + 1}`,
    tint: Services.prefs.getStringPref(TINT, "preset"),
    secondary: ""
  };

  try {
    return {
      ...fallback,
      ...JSON.parse(Services.prefs.getStringPref(
        PERSONAL + key, "{}"
      ))
    };
  } catch {
    return fallback;
  }
}

function writePersonal(key, settings) {
  Services.prefs.setStringPref(
    PERSONAL + key, JSON.stringify(settings)
  );
}

function selectedPersonal() {
  const key = Services.prefs.getStringPref(WALL_PREF, "theme");
  return SLOTS.includes(key) ? key : null;
}

async function updateAccent() {
  const personal = selectedPersonal();
  const tint = personal
    ? readPersonal(personal).tint
    : Services.prefs.getStringPref(TINT, "preset");
  let accent = isHex(tint) ? tint : "";
  if (tint === "auto") {
    seedsPromise ??= fetch("chrome://branding/content/kairo-home/seeds.json").then(r => r.json());
    const seeds = await seedsPromise;
    const choice = Services.prefs.getStringPref(WALL_PREF, "theme");
    const key = choice === "theme" ? Services.prefs.getStringPref(THEME_PREF, DEFAULT_THEME) : choice;
    const seed = SLOTS.includes(key) ? Services.prefs.getStringPref(`kairo.canvas.seed.${key}`, "") : seeds[key];
    if (isHex(seed)) {
      const channels = seed.slice(1).match(/../g).map(n => parseInt(n, 16));
      // Lift dark samples for controls on the dark browser chrome.
      const lift = Math.max(0, (168 - Math.max(...channels)) / 180);
      accent = "#" + channels.map(n => Math.round(n + (255-n)*lift).toString(16).padStart(2,"0")).join("");
    }
  }
  if (Services.prefs.getStringPref(ACCENT, "") !== accent) Services.prefs.setStringPref(ACCENT, accent);
  const savedSecondary = personal
    ? readPersonal(personal).secondary : "";
  const secondary = isHex(savedSecondary) ? savedSecondary : "";
  if (Services.prefs.getStringPref(SECONDARY, "") !== secondary) {
    Services.prefs.setStringPref(SECONDARY, secondary);
  }
  return { tint, accent, secondary };
}

let wallpaperQueue = Promise.resolve();
export class KairoHomeParent extends JSWindowActorParent {
  actorCreated() {
    this._themeObserver = () => {
      if (!this.browsingContext?.parent && !this.browsingContext?.usePrivateBrowsing) {
        this.sendAsyncMessage("KairoHome:ThemeChanged");
      }
    };
    Services.prefs.addObserver(THEME_PREF, this._themeObserver);
    this._wallpaperObserver = () => {
      try {
        if (this.browsingContext.usePrivateBrowsing ||
            this.browsingContext.parent) {
          return;
        }

        this.sendAsyncMessage("KairoHome:WallpaperChanged");
      } catch {
        // The tab may already be closing.
      }
    };

    Services.obs.addObserver(
      this._wallpaperObserver,
      "kairo-wallpaper-changed"
    );
  }

  didDestroy() {
    if (this._themeObserver) {
      Services.prefs.removeObserver(THEME_PREF, this._themeObserver);
      this._themeObserver = null;
    }
    if (this._wallpaperObserver) {
      Services.obs.removeObserver(
        this._wallpaperObserver,
        "kairo-wallpaper-changed"
      );
      this._wallpaperObserver = null;
    }
  }
  receiveMessage(message) {
    const uri = this.manager.documentURI?.spec;

    if (!["about:home", "about:newtab"].includes(uri)) {
      throw new Error("Invalid Kairo Home origin");
    }

    if (this.browsingContext.parent ||
        this.browsingContext.usePrivateBrowsing) {
      throw new Error("Kairo storage unavailable");
    }

    // A layer for an empty document is not a ready Home page. Warm only the
    // existing preload, after its wallpaper decodes; never activate a tab.
    if (message.name === "KairoHome:Ready") {
      const browser = this.browsingContext.embedderElement;
      if (uri === "about:newtab" && browser?.getAttribute("preloadedState") === "preloaded" &&
          browser.remoteType === "privilegedabout" && this.manager === this.browsingContext.currentWindowGlobal) {
        browser.renderLayers = true;
      }
      return true;
    }
    if (message.name === "KairoHome:GetTheme" || message.name === "KairoHome:SetTheme") {
      return this.handleTheme(message);
    }
    const operation = wallpaperQueue.then(() => this.handleWallpaperMessage(message));
    wallpaperQueue = operation.catch(() => {});
    return operation;
  }

  async handleTheme({ name, data }) {
    const palettes = await readThemes();
    if (name === "KairoHome:SetTheme") {
      if (typeof data !== "string" || !Object.hasOwn(palettes, data)) {
        throw new Error("Invalid Kairo theme");
      }
      Services.prefs.setStringPref(THEME_PREF, data);
      await updateAccent();
    }
    const selected = Services.prefs.getStringPref(THEME_PREF, DEFAULT_THEME);
    return { palettes, selected: Object.hasOwn(palettes, selected) ? selected : DEFAULT_THEME };
  }

  async handleWallpaperMessage(message) {
    const directory = PathUtils.join(
      PathUtils.profileDir, "wallpaper", "kairo"
    );

    // Map only internal slot IDs to paths; the first retains legacy imports.
    const file = key => PathUtils.join(directory, `background${SLOTS.indexOf(key) || ""}.jpg`);
    const keys = [...Object.keys(await readThemes()), ...SLOTS];
    const changed = async () => {
      await updateAccent();
      Services.obs.notifyObservers(null, "kairo-wallpaper-changed");
      return true;
    };
    switch (message.name) {
      case "KairoHome:GetWallpaper": {
        const library = {};
        if (await IOUtils.exists(directory)) {
          const files = new Set(await IOUtils.getChildren(directory));
          for (const key of SLOTS) {
            if (files.has(file(key))) library[key] = (await IOUtils.stat(file(key))).lastModified;
          }
        }
        if (library.custom && !Services.prefs.prefHasUserValue(WALL_PREF)) {
          Services.prefs.setStringPref(WALL_PREF, "custom");
        }
        let choice = Services.prefs.getStringPref(WALL_PREF, "theme");
        if (choice !== "theme" && !keys.includes(choice)) {
          choice = "theme";
          Services.prefs.setStringPref(WALL_PREF, choice);
        }
        const frames = {};
        for (const key of keys) {
          const raw = Services.prefs.getStringPref(FRAME + key, "");
          if (raw) {
            try { frames[key] = JSON.parse(raw); } catch { /* Use centred defaults. */ }
          }
        }
        const personal = {};
        for (const key of Object.keys(library)) {
          personal[key] = readPersonal(key);
          if (!Services.prefs.prefHasUserValue(PERSONAL + key)) {
            writePersonal(key, personal[key]);
          }
        }
        return {
          choice, library, frames, personal,
          ...await updateAccent()
        };
      }
      case "KairoHome:Frame": {
        const { key, frame } = message.data;
        if (!keys.includes(key) || !Array.isArray(frame) || frame.length !== 3 ||
            !frame.every((n,i) => Number.isInteger(n) && (i === 2 ? n >= 100 && n <= 250 : n >= 0 && n <= 100))) {
          throw new Error("Invalid frame");
        }
        Services.prefs.setStringPref(FRAME + key, JSON.stringify(frame));
        return changed();
      }
      case "KairoHome:RenamePersonal": {
        const { key, name } = message.data || {};
        if (!SLOTS.includes(key) ||
            !await IOUtils.exists(file(key)) ||
            typeof name !== "string" ||
            !name.trim() || name.trim().length > 40) {
          throw new Error("Invalid personal theme name");
        }
        writePersonal(key, {
          ...readPersonal(key),
          name: name.trim()
        });
        return changed();
      }
      case "KairoHome:Secondary": {
        const { key, color } = message.data || {};
        if (!SLOTS.includes(key) ||
            key !== selectedPersonal() ||
            !await IOUtils.exists(file(key)) ||
            !isHex(color)) {
          throw new Error("Invalid secondary colour");
        }
        writePersonal(key, {
          ...readPersonal(key),
          secondary: color
        });
        return changed();
      }
      case "KairoHome:Tint": {
        const tint = message.data;
        if (!isHex(tint) && !["auto", "preset"].includes(tint)) throw new Error("Invalid tint");
        const key = selectedPersonal();
        if (key) {
          writePersonal(key, {
            ...readPersonal(key),
            tint,
            secondary: ["auto", "preset"].includes(tint)
              ? "" : readPersonal(key).secondary
          });
        } else {
          Services.prefs.setStringPref(TINT, tint);
        }
        return changed();
      }
      case "KairoHome:ChooseWallpaper": {
        const choice = message.data;
        if (choice !== "theme" && (!keys.includes(choice) ||
            (SLOTS.includes(choice) && !await IOUtils.exists(file(choice))))) {
          throw new Error("Invalid wallpaper choice");
        }
        Services.prefs.setStringPref(WALL_PREF, choice);
        return changed();
      }
      case "KairoHome:SaveWallpaper": {
        const { bytes, seed } = message.data;
        if (!isHex(seed) || !(bytes instanceof Uint8Array) || bytes.length > 12 * 1024 ** 2 ||
            bytes[0] !== 255 || bytes[1] !== 216 || bytes[2] !== 255 ||
            bytes.at(-2) !== 255 || bytes.at(-1) !== 217) throw new Error("Invalid wallpaper");
        await IOUtils.makeDirectory(directory, { ignoreExisting: true, createAncestors: true });
        const files = new Set(await IOUtils.getChildren(directory));
        const key = SLOTS.find(slot => !files.has(file(slot)));
        if (!key) throw new Error("Gallery full");
        const path = file(key);
        await IOUtils.write(path, bytes, { tmpPath: `${path}.tmp`, noOverwrite: true });
        Services.prefs.setStringPref(`kairo.canvas.seed.${key}`, seed);
        writePersonal(key, {
          name: `Import ${Number(key.slice(6)) + 1}`,
          tint: "auto",
          secondary: ""
        });
        Services.prefs.setStringPref(WALL_PREF, key);
        return changed();
      }
      case "KairoHome:ResetWallpaper": {
        const key = message.data;
        if (!SLOTS.includes(key) || key !== Services.prefs.getStringPref(WALL_PREF, "theme")) {
          throw new Error("Select an imported image first");
        }
        await IOUtils.remove(file(key), { ignoreAbsent: true });
        Services.prefs.clearUserPref(FRAME + key);
        Services.prefs.clearUserPref(PERSONAL + key);
        Services.prefs.clearUserPref(`kairo.canvas.seed.${key}`);
        Services.prefs.setStringPref(WALL_PREF, "theme");
        return changed();
      }
      default:
        throw new Error("Unknown Kairo Home message");
    }
  }
}
