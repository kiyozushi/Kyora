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

    print("Extracting firefox source...", flush=True)

    with tempfile.TemporaryDirectory(dir=work) as tmp:
        subprocess.run(['tar.exe', '-xf', str(archive), '-C', tmp], check=True)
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
