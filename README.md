<p align="center"><img src="branding/orbit-128.png" width="88" alt="Kyora logo"></p>

<h1 align="center">Kyora</h1>
<p align="center"><strong>Your browser, your way.</strong></p>
<p align="center"><a href="https://github.com/kiyozushi/Kyora/releases/tag/v0.1.0-alpha.1">First Light · Alpha 1</a> &nbsp;·&nbsp; <a href="https://github.com/kiyozushi/Kyora/issues">Report a bug</a> &nbsp;·&nbsp; <a href="https://discord.gg/Qm77hy325p">Kairo Discord</a></p>

Kyora is an independent Firefox-based browser by **kiyozushi**, part of the Kairo ecosystem. Pick a landscape for your new tabs, frame your own wallpaper and let its colours carry through to the toolbar and tabs.

## Download First Light

| Platform | Download | Tested on |
| --- | --- | --- |
| Windows x64 | [Windows ZIP](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-windows-x64.zip) · [SHA-256](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-windows-x64.zip.sha256) | Windows 10 x64 |
| Linux x86_64 | [Linux tar.xz](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-linux-x86_64.tar.xz) · [SHA-256](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-linux-x86_64.tar.xz.sha256) | EndeavourOS on Wayland |

> [!IMPORTANT]
> This is an experimental alpha. Automatic browser updates are disabled. Get security updates manually from [Releases](https://github.com/kiyozushi/Kyora/releases). Keep your usual browser for sensitive browsing and use the separate test profile below.

Windows 11 testing covered an earlier development build. The Windows executable has no Authenticode signature. The [release assets](https://github.com/kiyozushi/Kyora/releases/tag/v0.1.0-alpha.1) include an Ed25519 signature for the SHA-256 manifest, the public key and individual checksums.

## Open Kyora

### Windows

Extract the entire ZIP. Open PowerShell inside the extracted `kyora` folder and run these commands.

```powershell
New-Item -ItemType Directory -Force -Path .\test-profile | Out-Null
.\kyora.exe -no-remote -profile "$PWD\test-profile"
```

### Linux

Save the archive and its SHA-256 file in the same directory. Open a terminal there and run these commands.

```bash
sha256sum -c kyora-0.1.0-alpha.1-linux-x86_64.tar.xz.sha256 &&
tar -xJf kyora-0.1.0-alpha.1-linux-x86_64.tar.xz &&
cd kyora &&
mkdir -p test-profile &&
./kyora -no-remote -profile "$PWD/test-profile"
```

On either platform, reopen Kyora by running the last line from inside the `kyora` folder. Your settings and imported wallpapers stay in `test-profile`. Back up that folder before replacing the extracted files.

## Canvas Studio

Open **Studio** on the home page and choose an **Official Theme**.

| Midnight | Sakura | Aurora | Eclipse | Frost | Sunset |
| :---: | :---: | :---: | :---: | :---: | :---: |
| ![Midnight landscape](home/tile-midnight.webp) | ![Sakura landscape](home/tile-sakura.webp) | ![Aurora landscape](home/tile-aurora.webp) | ![Eclipse landscape](home/tile-eclipse.webp) | ![Frost landscape](home/tile-frost.webp) | ![Sunset landscape](home/tile-sunset.webp) |

Try **Sakura** with the **Midnight** wallpaper. Turn on **Wallpaper colours** to see how the toolbar changes, or choose **Accent** to set a colour yourself.

Use **Browse** to import a PNG, JPEG or WebP up to 12 MiB. Each profile stores up to 12 imports. Adjust zoom and position under **Framing**, then open a new tab to see the result.

## Feedback and credits

[Open an issue](https://github.com/kiyozushi/Kyora/issues/new) with your operating system, Kyora version, steps to reproduce the problem and what happened. Remove personal details from screenshots before sharing.

Created by **kiyozushi**. Special thanks to **Nico**, Kyora’s first external Windows tester, and to Mozilla and the Firefox contributors.

## Source and licensing

First Light is based on Firefox 162.0.2. Download the [release source overlay](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-source-overlay.tar.xz) ([SHA-256](https://github.com/kiyozushi/Kyora/releases/download/v0.1.0-alpha.1/kyora-0.1.0-alpha.1-source-overlay.tar.xz.sha256)) and follow the included `SOURCE.txt` for the Linux and Windows source trees. Use this overlay together with the upstream Firefox source specified there.

MPL-covered files and their modifications remain available under the [Mozilla Public License 2.0](release/MPL-2.0.txt). See the [release notice](release/NOTICE.txt) and `about:license` in Kyora for further details. Mozilla does not sponsor or endorse Kyora.

<details>
<summary><strong>Developer setup and native builds</strong></summary>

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

## Windows x64 development build

Use Windows 10/11 x64, at least 40 GB free, and the [MozillaBuild shell](https://firefox-source-docs.mozilla.org/setup/windows_build.html). Clone to a short path without spaces, such as `C:/Kyora`. From the repository root in MozillaBuild:

```bash
mkdir -p .firefox
curl -fL https://archive.mozilla.org/pub/firefox/releases/162.0.2/source/firefox-162.0.2.source.tar.xz -o .firefox/firefox-162.0.2.source.tar.xz
python3 build/windows.py prepare
python3 build/windows.py build
python3 build/windows.py test
python3 build/windows.py run
```

Prepare verifies the pinned SHA-512, extracts a fresh source tree and runs Mozilla's bootstrap with `--no-interactive`. Use build, test and run for subsequent iterations. The Windows object tree and profile are separate from Linux. `python3 tests/platforms.py` checks inputs only. For the published Alpha 1 build inputs, use the release source overlay linked above.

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

</details>
