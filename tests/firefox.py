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

def test():
    call('WebDriver:NewSession', capabilities={})
    manifest = ROOT / 'home/manifest.json'
    assert manifest.exists(), 'Kairo new-tab extension not implemented'
    call('Addon:Install', path=str(manifest.parent), temporary=True)
    # A test-only helper opens a normal tab without privileged browser automation.
    helper = Path(profile, 'open-tab')
    helper.mkdir()
    (helper/'manifest.json').write_text(json.dumps({'name':'Tab test','version':'1.0','manifest_version':2,'background':{'scripts':['open.js']}}))
    (helper/'open.js').write_text('browser.tabs.create({});')
    call('Addon:Install', path=str(helper), temporary=True)
    time.sleep(.7)
    call('WebDriver:SwitchToWindow', handle=call('WebDriver:GetWindowHandles')[-1])
    for _ in range(50):
        if js('return document.title') == 'Kairo Home': break
        time.sleep(.1)
    assert js('return document.querySelector("time")?.innerText.length > 3'), js('return location.href')
    print('PASS Firefox about:newtab loads Kairo Home and clock')

    assert js('return !!document.querySelector("#wallpaper")'), 'Missing wallpaper picker'
    js('document.querySelector("#studio").click()')
    file = Path(profile, 'test.png')
    import base64
    file.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))
    def upload():
        el = call('WebDriver:FindElement', using='css selector', value='#wallpaper')['value']
        call('WebDriver:ElementSendKeys', id=next(iter(el.values())),text=str(file))
        time.sleep(.5)
    upload()
    custom = 'return document.querySelector("#scene").src.startsWith("data:image/") && document.querySelector("#scene").naturalWidth > 0'
    assert js(custom), js('return document.body.innerText')
    call('WebDriver:Refresh')
    time.sleep(.4)
    assert js(custom)
    print('PASS custom background import and refresh')
    js('document.querySelector("#studio").click()')
    file.write_bytes(b'bad data')
    upload()
    assert js(custom) and js('return !!document.querySelector("#status").textContent')
    js('document.querySelector("#reset").click()')
    time.sleep(.3)
    assert js('return document.querySelector("#scene").naturalWidth > 1')
    print('PASS corrupt file rejected and original art restored')

with tempfile.TemporaryDirectory() as profile:
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    Path(profile,'user.js').write_text(f'user_pref("marionette.port", {port});\nuser_pref("browser.shell.checkDefaultBrowser", false);\n')
    proc = subprocess.Popen(['firefox','-headless','-no-remote','-profile',profile,'--marionette','about:blank'], env=dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"), stdout=subprocess.DEVNULL)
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
                test()
            finally:
                call("Marionette:Quit", flags=["eForceQuit"])
    finally:
        try: proc.wait(timeout=4)
        except subprocess.TimeoutExpired: proc.terminate()
        proc.wait(timeout=15)