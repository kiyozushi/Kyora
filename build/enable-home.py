#!/usr/bin/env python3

from pathlib import Path
import re

root = Path(__file__).resolve().parent.parent
src = root / ".firefox/firefox-162.0.2"

redirector = (
    src / "browser/components/newtab/AboutNewTabRedirector.sys.mjs"
)

text = redirector.read_text()

url = "chrome://branding/content/kairo-home/index.html"

replacement = (
    '  get defaultURL() {\n'
    f'    return "{url}";\n'
    '  }\n\n'
)

text, count = re.subn(
    r"  get defaultURL\(\) \{.*?\n  \}\n\n",
    replacement,
    text,
    count=1,
    flags=re.S,
)

assert count == 1, "Could not locate defaultURL"

redirector.write_text(text)

# Prevent Activity Stream event handling on our Home page.
actor = src / "browser/actors/AboutNewTabChild.sys.mjs"
text = actor.read_text()

marker = "  async handleEvent(event) {"

old_guard = marker + """
    // Kairo Home does not use Activity Stream.
    return;
"""

text = text.replace(old_guard, marker, 1)

guard = marker + """
    // Skip Activity Stream events for Kairo Home.
    if (this.document?.documentElement?.hasAttribute("data-kairo-home")) {
      return;
    }
"""

if guard not in text:
    assert marker in text
    text = text.replace(marker, guard, 1)

if guard not in text:
    assert marker in text
    text = text.replace(marker, guard, 1)

actor.write_text(text)

# Development defaults.
prefs = src / "browser/app/profile/firefox.js"

settings = {
    "browser.startup.homepage.abouthome_cache.enabled": False,
    "browser.newtabpage.activity-stream.remote-renderer.enabled": False,
    "browser.newtabpage.activity-stream.selfLoading.enabled": True,
    "browser.newtabpage.activity-stream.showSponsored": False,
    "browser.newtabpage.activity-stream.showSponsoredTopSites": False,
    "browser.newtabpage.activity-stream.feeds.section.topstories": False,
    "browser.newtabpage.activity-stream.feeds.system.topstories": False,
    "browser.newtabpage.activity-stream.feeds.weatherfeed": False,
    "browser.newtabpage.activity-stream.showWeather": False,
    "browser.newtabpage.activity-stream.telemetry": False,
    "browser.newtabpage.activity-stream.feeds.telemetry": False,
    "browser.startup.homepage_override.mstone": "ignore",
    "browser.startup.firstrunSkipsHomepage": True,
    "browser.startup.homepage": "about:home",
    "browser.startup.page": 1,
}

text = prefs.read_text()

begin = "// BEGIN KAIRO HOME DEFAULTS"
end = "// END KAIRO HOME DEFAULTS"

text = re.sub(
    re.escape(begin) + r".*?" + re.escape(end),
    "",
    text,
    flags=re.S,
)

lines = [begin]

for name, value in settings.items():
    import json
    lines.append(f'pref("{name}", {json.dumps(value)});')

lines.append(end)

prefs.write_text(text.rstrip() + "\n\n" + "\n".join(lines) + "\n")

print("Kairo Home redirect enabled.")
print("Activity Stream page events disabled.")
print("Kairo Home development defaults applied.")
