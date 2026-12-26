# Kyora

**Your browser, Your way.** · Designed by kiyozushi

Kyora is a Firefox-based browser in the Kairo ecosystem. Open **Studio** on the home page to choose a landscape, import a wallpaper or match the browser toolbar to your image.

## Alpha 1 testing

The Linux x86_64 package passed a local smoke test on EndeavourOS under Wayland. Windows x64 testing is pending. Automatic updates have not been verified. Use a separate test profile and keep your usual browser as the default.

## Try the Linux package

Place the archive and its matching checksum in an empty directory. Open a terminal there and run the following in Fish. The browser opens only if verification and extraction succeed.

```fish
sha256sum -c kyora-0.1.0-alpha.1-linux-x86_64.tar.xz.sha256
and tar -xJf kyora-0.1.0-alpha.1-linux-x86_64.tar.xz
and mkdir -p test-profile
and ./kyora/kyora -no-remote -profile "$PWD/test-profile"
```

To keep your settings, close Kyora and run the following from the same directory.

```fish
./kyora/kyora -no-remote -profile "$PWD/test-profile"
```

## Canvas Studio

Choose **Midnight**, **Sakura**, **Aurora**, **Eclipse**, **Frost** or **Sunset** under **Official Themes**. To mix a palette with a different landscape, pick a separate **Wallpaper**. Enable **Wallpaper colours** to derive the toolbar accents from that image.

Use **Browse** to import a PNG, JPEG or WebP up to 12 MiB. Each profile can store up to 12 imports. Adjust the zoom and position under **Framing**, then open a new tab to see the result.

## Native development

The development paths, browser/branding/kairo directory and kairo.canvas preferences retain their original identifiers for compatibility.

Select a palette in **Home → Studio → Official Themes**. The profile pref `kairo.canvas.theme` defaults to Midnight. Home uses the native actors, while browser and About windows use a generated privileged stylesheet with live `-moz-pref` rules. No theme stylesheet is injected into web content. Private windows and forced colour modes keep native browser styling.

### Existing native build

Run only the apply scripts relevant to your changes. For changes to `home/themes.json`, regenerate **both** Home and browser chrome. `native/chrome.css` contains the shared browser rules. Do not change the generated Firefox files directly.

```fish
./.local-tools/node --check home/home.js
python3 build/apply-home.py
python3 build/apply-canvas.py
python3 build/apply-chrome.py
./build/mach build faster
python3 tests/firefox.py
```

Quit the previous development instance before launching with the same profile. Use the wrapper below: `build faster` does not change the Gecko build ID, so `build/mach run` asks Gecko to refresh its startup caches on each development launch. Running the binary directly bypasses this safeguard. No profile reset or full rebuild is needed.

```fish
mkdir -p .firefox/kairo-profile
./build/mach run -- -no-remote -profile "$PWD/.firefox/kairo-profile"
```

`tests/firefox.py` launches the compiled browser with a disposable profile, enabling Marionette system access only for those child processes. It deliberately submits an invalid preset to check rejection. The old `./kairo-dev` WebExtension launcher cannot exercise native actors or browser chrome.

## Windows x64 · experimental source build, not yet verified on Windows

Use Windows 10/11 x64, at least 40 GB free, and the [MozillaBuild shell](https://firefox-source-docs.mozilla.org/setup/windows_build.html). Clone to a short path without spaces, such as `C:/Kyora`. From the repository root in MozillaBuild:

```bash
mkdir -p .firefox
curl -fL https://archive.mozilla.org/pub/firefox/releases/162.0.2/source/firefox-162.0.2.source.tar.xz -o .firefox/firefox-162.0.2.source.tar.xz
python3 build/windows.py prepare
python3 build/windows.py build
python3 build/windows.py test
python3 build/windows.py run
```

Prepare verifies the pinned SHA-512, extracts a fresh source tree and runs Mozilla's bootstrap with `--no-interactive`. Use build, test and run for subsequent iterations. The Windows object tree and profile are separate from Linux. `python3 tests/platforms.py` checks inputs only. Do not distribute builds until native testing, update isolation, licensing and signing have been reviewed.

## Initial native setup

Mozilla release **162.0.2**, source revision `b9752a64d66f3a56ba7c6ae2811da23650f41a50` from the release tarball. `build/firefox.sha512` pins the source. This is a snapshot without upstream Git history; keep Kairo changes as separate patches. The local `.firefox/` tree is ignored. This development build has not been audited for public distribution or automatic updates.

On x86_64 Arch with Clang/LLVM/LLD 23, Rust/Cargo, Node, Python 3, GTK3, standard desktop build dependencies, curl and bsdtar:

```fish
./build/prepare
python3 build/apply-branding.py
python3 build/apply-home.py
python3 build/enable-home.py
python3 build/apply-canvas.py
python3 build/apply-chrome.py
./build/mach configure
nice -n 12 ./build/mach build -j4 2>&1 | tee .firefox/build.log
```

Canvas Studio matches the wallpaper to the theme by default. Choose one of the six landscapes or your imported image to pin it independently. Switching presets does not delete the imported copy. `python3 artwork/landscapes.py` (Pillow and NumPy) regenerates the six bundled WebPs and a local contact sheet in `.firefox/`. Run `python3 artwork/tiles.py` (Pillow 12.1+) for gallery previews and palette seeds. Canvas Studio stores up to 12 imports locally and remembers zoom and position for each landscape. Wallpaper colours sample the selected image; Accent overrides the seed, and Reset returns to the preset. `python3 tests/tab_frames.py` uses Firefox profiler screenshots in a temporary profile to check for placeholder flashes. After regenerating artwork, run `python3 build/apply-home.py` and `./build/mach build faster`.

Do not run a second build against the same object tree. `./build/prepare --check` verifies cached archives and probes the local WASI toolchain without re-extracting packages. `build/arch.lock` pins Arch package digests for NASM, cbindgen and the WASI tools. The wrapper points Mach at these local tools, Mozilla state and object directory `.firefox/obj-162.0.2`. Browser tests and debug symbols are omitted in this development configuration, not sandboxing. To check a completed build:

```fish
.firefox/obj-162.0.2/dist/bin/kyora --version
mkdir -p .firefox/native-profile
.firefox/obj-162.0.2/dist/bin/kyora -no-remote -profile "$PWD/.firefox/native-profile" about:blank
```
