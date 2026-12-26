"""Update only the distributor link in the Firefox desktop licence header."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
page = root/'.firefox/firefox-162.0.2/browser/base/content/overrides/app-license.html'
old = b'<a href="https://www.mozilla.org/">Mozilla</a> under the Mozilla Public'
new = b'<a href="https://github.com/kiyozushi/Kyora">kiyozushi (Kyora)</a> under the Mozilla Public'
data = page.read_bytes()
if data.count(old) == 1 and new not in data:
    page.write_bytes(data.replace(old, new, 1))
elif data.count(new) != 1 or old in data:
    raise SystemExit('Unexpected app-license.html. Review the upstream wording.')
print('Kyora distributor link confirmed.')
