"""Real Firefox smoke test using an ephemeral profile and Marionette."""
import os, json, socket, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def receive():
    length = b''
    while (c := stream.read(1)) != b':':
        if not c:
            raise EOFError()
        length += c
    return json.loads(stream.read(int(length)))

def call(command, **params):
    data = json.dumps([0, 1, command, params]).encode()
    sock.sendall(str(len(data)).encode() + b':' + data)
    _, _, error, result = receive()
    assert not error, error
    return result

def js(script):
    return call('WebDriver:ExecuteScript', script=script, args=[], newSandbox=True)['value']

def wait_for(expression):
    for _ in range(100):
        if js('return ' + expression):
            return
        time.sleep(.05)
    raise AssertionError((expression, js('return [location.href,document.body?.innerText.slice(0,500)]')))


binary = ROOT / '.firefox' / ('obj-win64/dist/bin/firefox.exe' if os.name == 'nt' else 'obj-162.0.2/dist/bin/firefox')
palettes = json.loads((ROOT / 'home/themes.json').read_text())


def chrome(script):
    call('Marionette:SetContext', value='chrome')
    try:
        return js(script)
    finally:
        call('Marionette:SetContext', value='content')


def check_window(name):
    palette = palettes[name]
    for _ in range(30):
        state = chrome("""
            const style = selector => getComputedStyle(document.querySelector(selector));
            return [style(':root').getPropertyValue('--kairo-accent').trim(),
                    style('#nav-bar').backgroundColor,
                    style('#TabsToolbar').backgroundColor,
                    style('#urlbar .urlbar-background').backgroundColor,
                    style('.tabbrowser-tab[visuallyselected] .tab-background').backgroundColor,
                    style('#sidebar-box').backgroundColor,
                    style('#urlbar-input').color,
                    style('#PanelUI-menu-button').getPropertyValue('--toolbarbutton-icon-fill-hover'),
                    style('#urlbar').getPropertyValue('--toolbar-field-border-color-focus'),
                    document.querySelector('.tabbrowser-tab:not([visuallyselected])')
                      ? style('.tabbrowser-tab:not([visuallyselected]) .tab-content').color : null];
        """)
        surface = 'rgb(%d, %d, %d)' % tuple(bytes.fromhex(palette['surface'][1:]))
        if state[:2] == [palette['accent'], surface]:
            assert state[5:7] == [surface, 'rgb(244, 244, 245)'], state
            print('PASS native', name, 'toolbar, sidebar, address text and accent')
            return state
        time.sleep(.05)
    raise AssertionError((name, state))


def test(restart):
    call('WebDriver:NewSession', capabilities={})
    wait_for('document.querySelector("time")?.innerText.length > 3')
    assert js('return document.documentURI') == 'about:home'
    signature = ['designed by kiyozushi', 'Your browser, Your way.']
    assert js('return document.title') == 'Kyora Home', js('return document.title')
    assert js('return Array.from(document.querySelectorAll("#signature span"), e => e.textContent)') == signature
    assert chrome('return document.title.includes("Kyora")')
    if os.getenv('KYORA_HOME_SHOT'):
        import base64
        wait_for('document.querySelector("#scene").naturalWidth > 0')
        Path(os.environ['KYORA_HOME_SHOT']).write_bytes(base64.b64decode(call('WebDriver:TakeScreenshot')['value']))
    js('document.querySelector("#studio").click()')
    wait_for('document.querySelectorAll("#themes input:checked").length === 1')
    assert js('return Array.from(document.querySelectorAll("#themes input"), e => e.value)') == list(palettes)
    current = 'document.querySelector("#themes input:checked")?.value'
    assert js('return ' + current) == ('Sunset' if restart else 'Midnight')
    check_window('Sunset' if restart else 'Midnight')
    def art(name):
        wait_for(f'document.querySelector("#scene").src.endsWith("/{name.lower()}.webp") && document.querySelector("#scene").naturalWidth === 3840')
    def choose(name):
        js(f'const el=document.querySelector("#landscape"); el.value="{name}"; el.dispatchEvent(new Event("change"))')
    if restart:
        art('Frost')
        wait_for('document.querySelector("#scene").style.transform === "scale(1.33)"')
        print('PASS independent Frost wallpaper persisted')
        print('PASS profile retains Sunset after restart')
        return
    print('PASS six presets and Midnight default')
    home = call('WebDriver:GetWindowHandle')['value']
    tab = call('WebDriver:NewWindow', type='tab')['handle']
    call('WebDriver:SwitchToWindow', handle=tab)
    call('WebDriver:Navigate', url='about:newtab')
    wait_for('document.documentElement.dataset.theme === "Midnight"')
    js('document.querySelector("#studio").click()')
    def check_switch(active, other):
        wait_for('document.querySelector("#scene").naturalWidth > 0')
        js("""
          const scene = document.querySelector('#scene');
          scene.dataset.stable = 'yes';
          new MutationObserver(() => scene.dataset.stable = 'no')
            .observe(scene, {attributes:true, attributeFilter:['src']});
        """)
        call('WebDriver:SwitchToWindow', handle=other)
        time.sleep(.2)
        call('WebDriver:SwitchToWindow', handle=active)
        time.sleep(.4)
        assert js('return document.querySelector("#scene").dataset.stable') == 'yes', 'Wallpaper reloaded on tab activation'
    check_switch(tab, home)
    assert js('return document.querySelectorAll("#gallery button img").length') == len(palettes), 'Only six official wallpapers should ship'
    assert js('return Array.from(document.querySelectorAll("#landscape option"), o => o.value)') == ['theme', *palettes]
    def slider(key, value):
        js(f'const el=document.getElementById("{key}"); el.value={value}; for (const evt of ["input","change"]) el.dispatchEvent(new Event(evt))')
    slider('zoom', 150)
    slider('panX', 22)
    slider('panY', 67)
    wait_for('document.querySelector("#scene").style.objectPosition === "22% 67%"')
    time.sleep(.35)
    call('WebDriver:SwitchToWindow', handle=home, focus=False)
    wait_for('document.querySelector("#scene").style.transform === "scale(1.5)"')
    call('WebDriver:SwitchToWindow', handle=tab)
    js('document.querySelector("#recenter").click()')
    wait_for('document.querySelector("#scene").style.transform === "scale(1)"')
    print('PASS thumbnails, live framing, sync and reset')
    states = []
    for name, colors in palettes.items():
        js(f'document.querySelector("#themes input[value={name}]").click()')
        wait_for(f'document.documentElement.dataset.theme === "{name}"')
        art(name)
        states.append(check_window(name))
        if os.getenv('KAIRO_CHROME_SCREENSHOTS'):
            import base64
            call('Marionette:SetContext', value='chrome')
            try:
                image = call('WebDriver:TakeScreenshot')['value']
                path = Path(os.environ['KAIRO_CHROME_SCREENSHOTS']) / f'{name}.png'
                path.write_bytes(base64.b64decode(image))
            finally:
                call('Marionette:SetContext', value='content')
        for key, expected in colors.items():
            assert js(f'return getComputedStyle(document.documentElement).getPropertyValue("--{key}").trim()') == expected
    js("""
      const root = document.documentElement;
      window.addEventListener('KairoHomeResponse', e => {
        if (e.detail.id === -1) root.dataset.rejected = String(!e.detail.ok);
      });
      window.dispatchEvent(new CustomEvent('KairoHomeRequest', {
        detail:{action:'setTheme',theme:'constructor',id:-1}
      }));
    """)
    wait_for('document.documentElement.dataset.rejected === "true"')
    print('PASS invalid preset rejected')
    # Inspect background DOM without firing a visibility refresh first.
    call('WebDriver:SwitchToWindow', handle=home, focus=False)
    wait_for('document.hidden && ' + current + ' === "Sunset"')
    call('WebDriver:SwitchToWindow', handle=home)
    if os.getenv('KAIRO_TEST_SCREENSHOT'):
        import base64
        image = call('WebDriver:TakeScreenshot')['value']
        Path(os.environ['KAIRO_TEST_SCREENSHOT']).write_bytes(base64.b64decode(image))
    wait_for(current + ' === "Sunset"')
    art('Sunset')
    print('PASS six palettes and matching 4K wallpapers synchronised')

    assert js('return !!document.querySelector("#wallpaper")'), 'Missing wallpaper picker'
    file = Path(profile, 'test.png')
    import base64
    file.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))
    def upload():
        el = call('WebDriver:FindElement', using='css selector', value='#wallpaper')['value']
        call('WebDriver:ElementSendKeys', id=next(iter(el.values())),text=str(file))
        time.sleep(.5)
    upload()
    custom = 'return document.querySelector("#scene").src.startsWith("moz-newtab-wallpaper://kairo/background.jpg") && document.querySelector("#scene").naturalWidth > 0'
    wait_for(custom.removeprefix('return '))
    call('WebDriver:SwitchToWindow', handle=tab, focus=False)
    wait_for('document.hidden && ' + custom.removeprefix('return '))
    print('PASS background tab received wallpaper without activation')
    call('WebDriver:SwitchToWindow', handle=home)
    call('WebDriver:Refresh')
    time.sleep(.4)
    assert js(custom)
    check_switch(home, tab)
    print('PASS custom background import, refresh and stable tab switches')
    js('document.querySelector("#studio").click()')
    choose('Aurora')
    art('Aurora')
    choose('custom')
    wait_for(custom.removeprefix('return '))
    print('PASS switching to Aurora preserves imported image')
    upload()
    wait_for('document.querySelector("#scene").src.includes("background1.jpg")')
    choose('custom')
    wait_for(custom.removeprefix('return '))
    print('PASS second imported image kept alongside first')
    file.write_bytes(b'bad data')
    upload()
    assert js(custom) and js('return !!document.querySelector("#status").textContent')
    js('document.querySelector("#reset").click()')
    art('Sunset')
    choose('Frost')
    art('Frost')
    js('document.querySelector("#auto").click()')
    wait_for('document.documentElement.dataset.automatic === "true"')
    assert js('return document.documentElement.style.getPropertyValue("--accent")') != palettes['Sunset']['accent']
    def accent():
        return chrome('return getComputedStyle(document.documentElement).getPropertyValue("--kairo-accent").trim()')
    assert accent() == js('return document.documentElement.style.getPropertyValue("--accent")')
    js('document.querySelector("#auto").click()')
    wait_for('document.documentElement.dataset.automatic === "false"')
    js('const p=document.querySelector("#picker"); p.value="#54e8ce"; p.dispatchEvent(new Event("change"))')
    wait_for('document.documentElement.style.getPropertyValue("--accent") === "#54e8ce"')
    assert accent() == '#54e8ce'
    js('document.querySelector("#original").click()')
    wait_for('document.documentElement.style.getPropertyValue("--accent") === "#fd7b00"')
    assert accent() == '#fd7b00'
    print('PASS native automatic and manual accents, preset reset')
    slider('zoom', 133)
    time.sleep(.4)
    print('PASS automatic colour extraction')
    print('PASS corrupt file rejected and original art restored')
    call('WebDriver:Navigate', url='data:text/html,<body style="background:rgb(21,34,55)">Kairo test</body>')
    assert js('return getComputedStyle(document.body).backgroundColor') == 'rgb(21, 34, 55)'
    assert not js('return getComputedStyle(document.body).getPropertyValue("--kairo-accent")')
    print('PASS ordinary page colours isolated')
    chrome('window.PanelUI.show()')
    time.sleep(.6)
    menu = chrome("""
        const menu = document.querySelector('#appMenu-popup');
        return [menu.state, getComputedStyle(menu).getPropertyValue('--panel-background-color'),
                getComputedStyle(menu).getPropertyValue('--panel-text-color')];
    """)
    assert menu == ['open', palettes['Sunset']['surface'], '#f4f4f5'], menu
    chrome('window.PanelUI.hide();window.openAboutDialog()')
    time.sleep(.8)
    about = chrome("""
        const about = Services.wm.getMostRecentWindow('Browser:About');
        const color = about.getComputedStyle(about.document.querySelector('#aboutDialogContainer')).backgroundColor;
        const identity = Array.from(about.document.querySelectorAll('#kyora-credit span'), el => el.textContent);
        const title = about.document.title;
        about.close();return [color, identity, title];
    """)
    assert about[:2] == [states[-1][1], signature] and 'Kyora' in about[2], about
    print('PASS Kyora identity and credit', about)
    print('PASS application menu and About dialog')
    chrome('window.OpenBrowserWindow({ private: true })')
    for _ in range(60):
        private = chrome("""
            const win = Services.wm.getMostRecentWindow('navigator:browser');
            const doc = win.document;
            if (!doc.documentElement.hasAttribute('privatebrowsingmode') ||
                !win.gBrowserInit?.delayedStartupFinished) return false;
            return [...doc.querySelectorAll('.private-browsing-indicator-icon, .private-browsing-indicator-button')]
                .some(el => el.getBoundingClientRect().width > 0 && win.getComputedStyle(el).visibility === 'visible')
                && !win.getComputedStyle(doc.documentElement).getPropertyValue('--kairo-hover');
        """)
        if private:
            break
        time.sleep(.1)
    assert private, 'Private window should retain its native indicator and styling'
    print('PASS native private window indicator visible')
    for column in (2, 3, 4, 7, 8, 9):
        assert len({state[column] for state in states}) == len(palettes), column
    print('PASS six distinct tab strips, address fields, selected and inactive tabs, button and focus tokens')

def run(profile, restart=False):
    global sock, stream
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    Path(profile,'user.js').write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n')
    proc = subprocess.Popen([str(binary),'-headless','-no-remote','-profile',profile,'--marionette','about:home'], env=dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"), stdout=subprocess.DEVNULL)
    try:
        for _ in range(120):
            try:
                sock = socket.create_connection(('127.0.0.1',port),timeout=20)
                break
            except ConnectionRefusedError: time.sleep(.1)
        else: raise TimeoutError('Firefox startup')
        with sock, sock.makefile('rb') as stream:
            receive()
            try:
                test(restart)
            finally:
                call("Marionette:Quit", flags=["eForceQuit"])
    finally:
        try: proc.wait(timeout=4)
        except subprocess.TimeoutExpired: proc.terminate()
        proc.wait(timeout=15)

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as profile:
        run(profile)
        run(profile, restart=True)
