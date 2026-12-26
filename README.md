# Kairo Browser · development

The first component is Kairo Home, a Firefox new-tab WebExtension. This is not yet a compiled Firefox fork. `design/Canvas.html` remains a standalone interaction study, not browser chrome.

## Run locally

Use desktop Firefox 142+, Node with npm and Python 3. On a fresh checkout run `npm ci --ignore-scripts`, then `./kairo-dev`. Wait for the temporary extension installation and press Ctrl+T. Close the development browser when done. Do not use this debug profile for sensitive browsing. It lives in `.dev-profile/`, outside the packaged extension. Never publish that directory.

Studio accepts JPEG, PNG or WebP up to 12 MiB. The browser stores a scaled JPEG in extension local storage, not in the source tree. Temporary add-on removal, a profile reset or clearing storage may erase the selection. The original `home/dusk.svg` is bundled. No external services are used by Home.

## Check

- `npm test`: launches headless Firefox with a disposable profile. Only this test process enables Marionette system access to inspect the extension page; it loads local fixtures only.
- `npm run lint`: web-ext validation.
- `./node_modules/.bin/web-ext build -s home`: unsigned development archive.

## Native Firefox baseline (separate from the extension)

Mozilla release **162.0.2**, source revision `b9752a64d66f3a56ba7c6ae2811da23650f41a50` from the release tarball. `build/firefox.sha512` pins the source. This is a snapshot without upstream Git history; keep Kairo changes as separate patches. The local `.firefox/` tree is ignored. This baseline has no Kairo branding or automatic upstream updates; use it only for development.

On x86_64 Arch with Clang/LLVM/LLD 23, Rust/Cargo, Node, Python 3, GTK3, standard desktop build dependencies, curl and bsdtar:

```fish
./build/prepare
./build/mach configure
nice -n 12 ./build/mach build -j4 2>&1 | tee .firefox/build.log
```

Do not run a second build against the same object tree. `./build/prepare --check` verifies cached archives and probes the local WASI toolchain without re-extracting packages. `build/arch.lock` pins Arch package digests for NASM, cbindgen and the WASI tools. The wrapper points Mach at these local tools, Mozilla state and object directory `.firefox/obj-162.0.2`. Browser tests and debug symbols are omitted in this development configuration, not sandboxing. To check a completed build:

```fish
.firefox/obj-162.0.2/dist/bin/firefox --version
mkdir -p .firefox/native-profile
.firefox/obj-162.0.2/dist/bin/firefox -no-remote -profile "$PWD/.firefox/native-profile" about:blank
```

Next: verify the unmodified binary, then integrate Home and implement the floating controls in native browser chrome. Do not draw simulated browser security UI over web content.
