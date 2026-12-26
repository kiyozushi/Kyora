let wallpaperQueue = Promise.resolve();
export class KairoHomeParent extends JSWindowActorParent {
  actorCreated() {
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
    if (this._wallpaperObserver) {
      Services.obs.removeObserver(
        this._wallpaperObserver,
        "kairo-wallpaper-changed"
      );
      this._wallpaperObserver = null;
    }
  }
  receiveMessage(message) {
  const operation = wallpaperQueue.then(
    () => this.handleWallpaperMessage(message)
  );

  wallpaperQueue = operation.catch(() => {});
  return operation;
}

async handleWallpaperMessage(message) {
    const uri = this.manager.documentURI?.spec;

    if (!["about:home", "about:newtab"].includes(uri)) {
      throw new Error("Invalid Kairo Home origin");
    }

    if (this.browsingContext.parent ||
        this.browsingContext.usePrivateBrowsing) {
      throw new Error("Wallpaper storage unavailable");
    }

    const directory = PathUtils.join(
      PathUtils.profileDir, "wallpaper", "kairo"
    );

    const path = PathUtils.join(directory, "background.jpg");

    switch (message.name) {
      case "KairoHome:GetWallpaper":
        return await IOUtils.exists(path);

      case "KairoHome:SaveWallpaper": {
        const bytes = message.data;

        if (!(bytes instanceof Uint8Array) ||
            bytes.length < 4 ||
            bytes.length > 12 * 1024 ** 2 ||
            bytes[0] !== 0xff ||
            bytes[1] !== 0xd8 ||
            bytes[2] !== 0xff) {
          throw new Error("Invalid wallpaper");
        }

        await IOUtils.makeDirectory(directory, {
          ignoreExisting: true,
          createAncestors: true,
        });

        await IOUtils.write(path, bytes, {
          tmpPath: `${path}.tmp`,
        });

        Services.obs.notifyObservers(null, "kairo-wallpaper-changed");

        return true;
      }

      case "KairoHome:ResetWallpaper":
        await IOUtils.remove(path, {
          ignoreAbsent: true,
        });

        Services.obs.notifyObservers(null, "kairo-wallpaper-changed");

        return true;

      default:
        throw new Error("Unknown Kairo Home message");
    }
  }
}
