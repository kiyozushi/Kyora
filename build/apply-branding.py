#!/usr/bin/env python3

from pathlib import Path
import shutil
import re
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
source = root / ".firefox/firefox-162.0.2"
branding = source / "browser/branding"
target = branding / "kairo"
assets = root / "branding"
subprocess.run([sys.executable, str(root / "build" / "apply-license.py")], check=True)

# Create a separate branding directory.
if not target.exists():
    shutil.copytree(branding / "nightly", target)

# Replace application display name.
config = target / "configure.sh"
text = config.read_text()
text = re.sub(
    r'^MOZ_APP_DISPLAYNAME=.*$',
    'MOZ_APP_DISPLAYNAME="Kyora"',
    text,
    flags=re.M,
)
if config.read_text() != text:
    config.write_text(text)

# Replace localised product names.
for name in ("brand.ftl", "brand.properties"):
    path = target / "locales/en-US" / name
    # Always derive the names from upstream, including on existing builds.
    text = (branding / "nightly/locales/en-US" / name).read_text()

    lines = []
    for line in text.splitlines():
        if not line.startswith("#") and "=" in line:
            line = line.replace("Firefox Nightly", "Kyora")
            line = line.replace("Nightly", "Kyora")
            line = line.replace("Firefox", "Kyora")
        lines.append(line)

    path.write_text("\n".join(lines) + "\n")

# Install Orbit application icons.
for size in (16, 24, 32, 48, 64, 128, 256):
    shutil.copy2(
        assets / f"orbit-{size}.png",
        target / f"default{size}.png",
    )

# Use Orbit for the Windows app and regular Start tiles, plus the 22px fallback.
for name, asset in (
    ("firefox.ico", "orbit.ico"),
    ("firefox64.ico", "orbit.ico"),
    ("default22.png", "orbit-22.png"),
    ("VisualElements_70.png", "orbit-70.png"),
    ("VisualElements_150.png", "orbit-150.png"),
):
    shutil.copy2(assets / asset, target / name)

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

print("Kyora native branding applied.")
print(f"Branding directory: {target}")

# Install Kyora wordmarks and Midnight styling.
for original, destination in (
    ("kyora-wordmark.svg", "firefox-wordmark.svg"),
    ("kyora-about-wordmark.svg", "about-wordmark.svg"),
    ("aboutDialog.css", "aboutDialog.css"),
):
    shutil.copy2(assets / original, content / destination)

print("Kyora wordmarks and Midnight styling applied.")

# Remove inherited Firefox startup promotional pages.
prefs = target / "pref/firefox-branding.js"
text = prefs.read_text()

for name in (
    "startup.homepage_override_url",
    "startup.homepage_welcome_url",
    "startup.homepage_welcome_url.additional",
):
    text = re.sub(
        rf'pref\("{re.escape(name)}",\s*".*?"\);',
        f'pref("{name}", "");',
        text,
    )

prefs.write_text(text)

print("Inherited Firefox welcome URLs cleared.")

# Kairo development privacy defaults.
prefs = target / "pref/firefox-branding.js"

marker = "// Kairo privacy defaults"
text = prefs.read_text().split(marker, 1)[0].rstrip()

prefs.write_text(text + "\n\n" + marker + """
pref("datareporting.policy.dataSubmissionEnabled", false);
pref("datareporting.healthreport.uploadEnabled", false);
pref("datareporting.usage.uploadEnabled", false);
pref("datareporting.policy.firstRunURL", "");
pref("browser.preonboarding.enabled", false);
pref("app.shield.optoutstudies.enabled", false);
pref("app.normandy.enabled", false);
pref("nimbus.enabled", false);
""")

print("Kairo privacy defaults applied.")

# Kyora application vendor.
config = source / "browser/moz.configure"
text = config.read_text()
updated = text.replace(
    'imply_option("MOZ_APP_VENDOR", "Mozilla")',
    'imply_option("MOZ_APP_VENDOR", "Kairo")',
)
if updated != text:
    config.write_text(updated)

print("Kyora application vendor applied.")
