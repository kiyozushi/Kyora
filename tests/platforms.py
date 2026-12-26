"""Validate native build configuration without pretending to run Windows."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
config = root / 'build/windows.mozconfig'
assert config.is_file(), 'Missing Windows x64 configuration'
assert 'browser/branding/kairo' in config.read_text()
assert 'obj-win64' in config.read_text()
assert 'x86_64-pc-windows-msvc' in config.read_text()
assert 'firefox.exe' in (root / 'tests/firefox.py').read_text()
subprocess.run([sys.executable, str(root / 'build/windows.py'), 'check'], check=True)
