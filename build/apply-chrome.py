#!/usr/bin/env python3
"""Package Canvas tokens and load them only in native browser and About documents."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.firefox/firefox-162.0.2/browser/base'
CONTENT = BASE / 'content'
URI = 'chrome://browser/content/kairo-chrome.css'


def render():
    palettes = json.loads((ROOT / 'home/themes.json').read_text())
    blocks = []
    for name, colors in palettes.items():
        if not re.fullmatch('[a-zA-Z]+', name) or set(colors) != {'accent', 'accent2', 'surface', 'line'}:
            raise ValueError(f'Invalid theme: {name}')
        if not all(re.fullmatch('#[0-9a-fA-F]{6}', color) for color in colors.values()):
            raise ValueError(f'Invalid colour in {name}')
        tokens = '\n'.join(f'  --kairo-{key}: {color};' for key, color in colors.items())
        rule = ':root {\n' + tokens + '\n}'
        if name == 'Midnight':
            blocks.insert(0, rule)
        else:
            blocks.append(f'@media -moz-pref("kairo.canvas.theme", "{name}") {{\n{rule}\n}}')
    if 'Midnight' not in palettes:
        raise ValueError('Missing Midnight fallback')
    blocks.append((ROOT / 'native/chrome.css').read_text())
    return '\n\n'.join(blocks)


def insert(path, anchor, line):
    text = path.read_text()
    if text.count(line) == 1:
        return
    if line in text or text.count(anchor) != 1:
        raise ValueError(f'Check the Kairo insertion point in {path}')
    path.write_text(text.replace(anchor, anchor + '\n' + line))


css = render()
target = CONTENT / 'kairo-chrome.css'
if not target.exists() or target.read_text() != css:
    target.write_text(css)
insert(BASE / 'jar.mn', '        content/browser/aboutDialog.css               (content/aboutDialog.css)',
       '        content/browser/kairo-chrome.css              (content/kairo-chrome.css)')
insert(CONTENT / 'browser.xhtml', '  <title data-l10n-id="browser-main-window-default-title"></title>',
       f'  <link rel="stylesheet" href="{URI}" />')
insert(CONTENT / 'aboutDialog.xhtml', '      href="chrome://branding/content/aboutDialog.css"\n    />',
       f'    <html:link rel="stylesheet" href="{URI}" />')
print('Packaged Canvas themes for browser and About windows.')
(CONTENT / 'kairo-accent.js').write_text((ROOT / 'native/accent.js').read_text())
insert(BASE / 'jar.mn', '        content/browser/kairo-chrome.css              (content/kairo-chrome.css)',
       '        content/browser/kairo-accent.js               (content/kairo-accent.js)')
insert(CONTENT / 'browser.xhtml', '  <script src="chrome://browser/content/browser-main.js"></script>',
       '  <script src="chrome://browser/content/kairo-accent.js"></script>')
insert(CONTENT / 'aboutDialog.xhtml', '  <script src="chrome://browser/content/utilityOverlay.js"/>',
       '  <script src="chrome://browser/content/kairo-accent.js"/>')
insert(CONTENT / 'aboutDialog.xhtml', '      <vbox id="rightBox">',
       '        <html:div id="kyora-credit"><html:span>designed by kiyozushi</html:span>'
       '<html:span>Your browser, Your way.</html:span></html:div>')
