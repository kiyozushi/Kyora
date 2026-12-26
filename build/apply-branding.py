#!/usr/bin/env python3

from pathlib import Path
import shutil
import re

root = Path(__file__).resolve().parent.parent
source = root / ".firefox/firefox-162.0.2"
branding = source / "browser/branding"
target = branding / "kairo"
assets = root / "branding"

# Create a separate branding directory.
if not target.exists():
    shutil.copytree(branding / "nightly", target)

# Replace application display name.
config = target / "configure.sh"
text = config.read_text()
text = re.sub(
    r'^MOZ_APP_DISPLAYNAME=.*$',
    'MOZ_APP_DISPLAYNAME="Kairo Browser"',
    text,
    flags=re.M,
)
config.write_text(text)

# Replace localised product names.
for name in ("brand.ftl", "brand.properties"):
    path = target / "locales/en-US" / name
    text = path.read_text()

    lines = []
    for line in text.splitlines():
        if not line.startswith("#") and "=" in line:
            line = line.replace("Firefox Nightly", "Kairo Browser")
            line = line.replace("Nightly", "Kairo")
            line = line.replace("Firefox", "Kairo Browser")
        lines.append(line)

    path.write_text("\n".join(lines) + "\n")

# Install Orbit application icons.
for size in (16, 24, 32, 48, 64, 128, 256):
    shutil.copy2(
        assets / f"orbit-{size}.png",
        target / f"default{size}.png",
    )

# Install About dialog artwork.
content = target / "content"

shutil.copy2(
    assets / "orbit.svg",
    content / "about-logo.svg",
)

for name, size in (
    ("about-logo.png", 128),
    ("about-logo@2x.png", 256),
    ("about.png", 256),
):
    shutil.copy2(
        assets / f"orbit-{size}.png",
        content / name,
    )

print("Kairo native branding applied.")
print(f"Branding directory: {target}")

# Install Kairo wordmarks and Midnight styling.
for original, destination in (
    ("kairo-wordmark.svg", "firefox-wordmark.svg"),
    ("kairo-about-wordmark.svg", "about-wordmark.svg"),
    ("aboutDialog.css", "aboutDialog.css"),
):
    shutil.copy2(assets / original, content / destination)

print("Kairo wordmarks and Midnight styling applied.")
