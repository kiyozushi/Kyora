export class KairoHomeChild extends JSWindowActorChild {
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
      get: "KairoHome:GetWallpaper",
      save: "KairoHome:SaveWallpaper",
      reset: "KairoHome:ResetWallpaper",
    };

    if (!Object.hasOwn(messages, action)) return;

    let result;

    try {
      let data = null;

      if (action === "save") {
        const image = detail.image;

        if (typeof image !== "string" ||
            !image.startsWith("data:image/jpeg;base64,") ||
            image.length > 17 * 1024 ** 2) {
          throw new Error("Invalid wallpaper");
        }

        const decoded = atob(image.split(",")[1]);

        data = Uint8Array.from(
          decoded, char => char.charCodeAt(0)
        );
      }

      const value = await this.sendQuery(
        messages[action], data
      );

      result = { id, ok: true, value };

    } catch {
      result = {
        id,
        ok: false,
        error: "Wallpaper operation failed."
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
