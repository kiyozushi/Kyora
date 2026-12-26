#!/usr/bin/env python3

from pathlib import Path
import shutil

root = Path(__file__).resolve().parent.parent
src = root / ".firefox/firefox-162.0.2"

actors = src / "browser/actors"
registry = src / "browser/components/DesktopActorRegistry.sys.mjs"

# Package our native actors.
names = (
    "KairoHomeChild.sys.mjs",
    "KairoHomeParent.sys.mjs",
)

for name in names:
    shutil.copy2(root / "native/actors" / name, actors / name)

# Register the modules in moz.build.
manifest = actors / "moz.build"
text = manifest.read_text()

for name in names:
    entry = f'    "{name}",'

    # Remove previous entries before reinserting.
    text = text.replace(entry + "\n", "")

    marker = '    "LightweightThemeChild.sys.mjs",'
    assert marker in text
    text = text.replace(marker, entry + "\n" + marker, 1)

manifest.write_text(text)

# Register the restricted Kairo Home actor.
text = registry.read_text()

registration = """
  KairoHome: {
    parent: {
      esModuleURI: "resource:///actors/KairoHomeParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/KairoHomeChild.sys.mjs",
      events: {
        KairoHomeRequest: {
          capture: true,
          wantUntrusted: true,
        },
      },
    },
    matches: ["about:home", "about:newtab"],
    remoteTypes: ["privilegedabout"],
    allFrames: false,
  },

"""

if "  KairoHome: {" not in text:
    marker = "  ContentSearch: {"
    assert marker in text
    text = text.replace(marker, registration + marker, 1)

registry.write_text(text)

print("Kairo Home actors packaged.")
print("Canvas Studio actor registered.")
