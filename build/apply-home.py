#!/usr/bin/env python3

from pathlib import Path
import shutil
import json

root = Path(__file__).resolve().parent.parent
src = root / ".firefox/firefox-162.0.2"
brand = src / "browser/branding/kairo"
home = root / "home"
target = brand / "content/kairo-home"

target.mkdir(parents=True, exist_ok=True)

files = (
    "index.html",
    "home.js",
    "style.css",
    "orbit.svg", "kyora.svg",
    "themes.json", "seeds.json", "studio.js",
    *(f"tile-{name.lower()}.webp" for name in json.loads((home / "themes.json").read_text())),
    *(f"{name.lower()}.webp" for name in json.loads((home / "themes.json").read_text())),
)

for name in files:
    shutil.copy2(home / name, target / name)

# Restrict the native page to bundled resources and local images.
page = target / "index.html"
html = page.read_text()

csp = (
    '<meta http-equiv="Content-Security-Policy" '
    'content="default-src \'none\'; '
    'script-src chrome:; style-src chrome:; '
    'img-src chrome: data: blob: moz-newtab-wallpaper:; '
    'object-src \'none\'; base-uri \'none\'; '
    'form-action \'none\';">'
)

html = html.replace(
    '<meta charset="utf-8">',
    '<meta charset="utf-8">' + csp,
    1,
)

# Use absolute bundled resource URLs for about:newtab.
for name in ("style.css", "home.js", "studio.js", "orbit.svg", "kyora.svg"):
    html = html.replace(
        f'href="{name}"',
        f'href="chrome://branding/content/kairo-home/{name}"'
    )
    html = html.replace(
        f'src="{name}"',
        f'src="chrome://branding/content/kairo-home/{name}"'
    )

page.write_text(html)

# Register the bundled Home resources.
manifest = brand / "content/jar.mn"
text = manifest.read_text()
# Retire the old prototype entries on existing incremental builds too.
for obsolete in ("dusk.svg", "tile-dusk.webp"):
    entry = f"  content/branding/kairo-home/{obsolete} (kairo-home/{obsolete})"
    text = text.replace(entry + "\n", "")

for name in files:
    entry = (
        f"  content/branding/kairo-home/{name}"
        f" (kairo-home/{name})"
    )

    if entry not in text:
        text = text.rstrip() + "\n" + entry + "\n"

manifest.write_text(text)

print("Kyora Home resources packaged.")
