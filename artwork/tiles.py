"""Generate lightweight Studio tiles and Paper-style colour seeds."""
from collections import Counter
from pathlib import Path
from PIL import Image
import json

home = Path(__file__).resolve().parents[1] / 'home'
seeds = {}
for name in json.loads((home / 'themes.json').read_text()):
    source = home / f'{name.lower()}.webp'
    with Image.open(source) as image:
        tile = image.convert('RGB').resize((320,180), Image.Resampling.LANCZOS)
        tile.save(home / f'tile-{name.lower()}.webp', quality=85)
        pixels = tile.resize((100,60)).get_flattened_data()
        bins = Counter(tuple(min(255,(n+8)//16*16) for n in pixel) for pixel in pixels)
        seed = max(bins, key=lambda c:(max(c)-min(c))**2 * bins[c]**.5)
        seeds[name] = '#' + bytes(seed).hex()
(home / 'seeds.json').write_text(json.dumps(seeds, indent=2)+'\n')
