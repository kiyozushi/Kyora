"""Sample actual Firefox compositor frames in a fresh, isolated profile (requires Pillow)."""
import tempfile, time
import firefox
from firefox import ROOT, call, chrome, wait_for

def test(restart):
    import base64,io
    from PIL import Image
    call('WebDriver:NewSession',capabilities={})
    wait_for('document.querySelector("#scene")?.naturalWidth > 0')
    time.sleep(1)
    print(chrome("""Services.profiler.StartProfiler(2000000,2,['screenshots','threads'],['GeckoMain','Compositor']);return [!!window.gBrowser.preloadedBrowser,Services.prefs.getBoolPref('browser.newtab.preload')]"""))
    time.sleep(.4)
    for x in range(12):
        for _ in range(60):
            if chrome('return !!window.gBrowser.preloadedBrowser?.hasLayers'): break
            time.sleep(.05)
        else: raise AssertionError('New tab did not pre-render')
        chrome('window.BrowserCommands.openTab();')
        time.sleep(.29)
    time.sleep(.6)
    chrome("""Services.profiler.getProfileDataAsync().then(p=>{const out=[];for(const t of p.threads){for(const m of t.markers.data){let d=m[t.markers.schema.data];if(d?.type==='CompositorScreenshot')out.push([m[1],t.stringTable[d.url]])}} window.framesKairo=out;Services.profiler.StopProfiler()})""")
    time.sleep(1)
    frames=chrome('return window.framesKairo')
    print(len(frames)); sheet=Image.new('RGB',(900,110*((len(frames)+4)//5)))
    for n,(tim,url) in enumerate(frames):
        im=Image.open(io.BytesIO(base64.b64decode(url.split(',')[1])))
        sheet.paste(im.resize((180,110)),(n%5*180,n//5*110))
    assert frames and len(frames) >= 4
    # Midnight has a bright moon against dark sky. Detect dark blanks too.
    blanks = sum(abs(sheet.getpixel((n%5*180+136,n//5*110+42))[0] -
                     sheet.getpixel((n%5*180+27,n//5*110+45))[0]) < 24 for n in range(len(frames)))
    print(f'{blanks} flat frames')
    bright = sum(sheet.getpixel((n%5*180+27,n//5*110+45))[0]>180 for n in range(len(frames)))
    print(f'{bright} bright placeholder frames in {len(frames)} screenshots')
    sheet.save(ROOT/'.firefox/frames.jpg')
    assert not blanks, "Flat frame during tab switch"
    assert not bright, 'Bright tab placeholder visible'

if __name__ == '__main__':
    firefox.test = test
    with tempfile.TemporaryDirectory() as profile:
        firefox.run(profile)
