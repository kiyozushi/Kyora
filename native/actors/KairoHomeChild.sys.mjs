export class KairoHomeChild extends JSWindowActorChild {
  receiveMessage({ name }) {
    const win = this.contentWindow;
    if (!win || !this.document?.documentElement?.hasAttribute("data-kairo-home")) return;
    if (name === "KairoHome:ThemeChanged") {
      win.dispatchEvent(new win.Event("KairoThemeChanged"));
    } else if (name === "KairoHome:WallpaperChanged") {
      win.dispatchEvent(new win.Event("KairoWallpaperChanged"));
    }
  }

  async handleEvent(event) {
    const doc = this.document;

    if (!["about:home", "about:newtab"].includes(doc.documentURI) ||
        !doc.documentElement.hasAttribute("data-kairo-home")) {
      return;
    }

    const detail = event.detail;

    if (!detail) return;

    const { action, id } = detail;

    const messages = {
      getTheme: "KairoHome:GetTheme",
      setTheme: "KairoHome:SetTheme",
      ready: "KairoHome:Ready",
      frame: "KairoHome:Frame",
      tint: "KairoHome:Tint",
      secondary: "KairoHome:Secondary",
      renamePersonal: "KairoHome:RenamePersonal",
      choose: "KairoHome:ChooseWallpaper",
      get: "KairoHome:GetWallpaper",
      save: "KairoHome:SaveWallpaper",
      reset: "KairoHome:ResetWallpaper",
    };

    if (!Object.hasOwn(messages, action)) return;

    let result;

    try {
      let data = action === "setTheme" ? detail.theme : null;

      if (action === "choose" || action === "reset") data = detail.choice;
      if (action === "frame") data = { key: detail.key, frame: detail.frame };
      if (action === "tint") data = detail.tint;
      if (action === "secondary") {
        data = { key: detail.key, color: detail.color };
      }
      if (action === "renamePersonal") {
        data = { key: detail.key, name: detail.name };
      }
      if (action === "save") {
        const image = detail.image;

        if (typeof image !== "string" ||
            !image.startsWith("data:image/jpeg;base64,") ||
            image.length > 17 * 1024 ** 2) {
          throw new Error("Invalid wallpaper");
        }

        const decoded = atob(image.split(",")[1]);

        data = { bytes: Uint8Array.from(decoded, char => char.charCodeAt(0)), seed: detail.seed };
      }

      const value = await this.sendQuery(
        messages[action], data
      );

      result = { id, ok: true, value };

    } catch {
      result = {
        id,
        ok: false,
        error: "Canvas Studio operation failed."
      };
    }

    if (this.document !== doc) return;

    const win = this.contentWindow;

    win.dispatchEvent(
      new win.CustomEvent("KairoHomeResponse", {
        detail: Cu.cloneInto(result, win)
      })
    );
  }
}
