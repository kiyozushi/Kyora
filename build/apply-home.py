#!/usr/bin/env python3

from pathlib import Path
import shutil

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
    "orbit.svg",
    "dusk.svg",
    "themes.json",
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
for name in ("style.css", "home.js", "orbit.svg", "dusk.svg"):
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

for name in files:
    entry = (
        f"  content/branding/kairo-home/{name}"
        f" (kairo-home/{name})"
    )

    if entry not in text:
        text = text.rstrip() + "\n" + entry + "\n"

manifest.write_text(text)

print("Kairo Home resources packaged.")
print("Native redirect not enabled yet.")
