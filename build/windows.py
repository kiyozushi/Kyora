"""Native x64 Windows developer build in MozillaBuild. Never use Linux's objdir."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
work = root / '.firefox'
src = work / 'firefox-162.0.2'
config = root / 'build/windows.mozconfig'
steps = ['apply-branding', 'apply-home', 'enable-home', 'apply-canvas', 'apply-chrome']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('action', choices=['check', 'prepare', 'build', 'test', 'run'])
action = parser.parse_args().action
for step in steps:
    if not (root / 'build' / (step + '.py')).is_file():
        raise SystemExit(f'Missing patch script: {step}')
if action == 'check':
    print('Windows build inputs present; native Windows testing still required.')
    sys.exit(0)
if sys.platform != 'win32' or ' ' in str(root):
    raise SystemExit('Use a native Windows MozillaBuild shell under a path without spaces.')
os.environ.update(MOZCONFIG=config.as_posix(), PYTHONUTF8='1')
if action == 'prepare':
    print('Verifying Firefox source checksum...', flush=True)
    expected, filename = (root / 'build/firefox.sha512').read_text().split()
    archive = work / filename
    digest = hashlib.sha512()
    with archive.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit('Source checksum mismatch')
    if src.exists():
        raise SystemExit('Source already present; refusing to overwrite it.')

    import shutil
    import time
    tar = Path(os.environ['SystemRoot']) / 'System32' / 'tar.exe'
    print(f'Extracting via {tar} (PATH resolves to {shutil.which("tar.exe")})', flush=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        def progress():
            free = shutil.disk_usage(tmp).free / (1024 ** 3)
            print(f'Extraction: {count:,} entries reported, {free:.1f} GiB free', flush=True)

        count = 0
        last = time.monotonic()
        progress()
        with subprocess.Popen([str(tar), '-xvf', str(archive), '-C', tmp],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors='replace') as proc:
            try:
                for line in proc.stdout:
                    if line.startswith(('x ', src.name + '/')):
                        count += 1
                    else:
                        print('tar:', line.rstrip()[:500], flush=True)
                    if count == 1 or time.monotonic() - last >= 30:
                        progress()
                        last = time.monotonic()
                status = proc.wait()
            except BaseException:
                proc.kill()
                raise
        progress()
        if status:
            raise SystemExit(f'Windows tar failed with status {status}')
        print('Extraction finished. Moving source tree...', flush=True)
        (Path(tmp) / src.name).rename(src)
if (src / 'browser/config/version.txt').read_text().strip() != '162.0.2':
    raise SystemExit('Unexpected Firefox version')


def mach(*args):
    subprocess.run([sys.executable, 'mach', *args], cwd=src, check=True)


if action == 'prepare':
    print('Starting non-interactive Mozilla bootstrap...', flush=True)
    mach('bootstrap', '--application-choice=browser', '--no-interactive')
elif action == 'build':
    for step in steps:
        subprocess.run([sys.executable, str(root / 'build' / (step + '.py'))], check=True)
    mach('build', '-j4')
elif action == 'test':
    subprocess.run([sys.executable, str(root / 'tests/firefox.py')], check=True)
elif action == 'run':
    profile = work / 'kyora-win-profile'
    profile.mkdir(exist_ok=True)
    os.environ['MOZ_PURGE_CACHES'] = '1'
    mach('run', '--', '-no-remote', '-profile', str(profile))
