"""Extract a checksum-verified Firefox .tar.xz using 7-Zip."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time


def seven_zip():
    installed = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / '7-Zip/7z.exe'
    if installed.is_file():
        return str(installed)
    found = shutil.which('7z.exe')
    if not found:
        raise SystemExit('7-Zip missing. Install 7-Zip x64 before running prepare.')
    return found


def run_stage(command, label, folder, tar_path, timeout, interval=30):
    start = time.monotonic()
    stop = threading.Event()
    count = None

    def sample():
        # Counting may take a while on NTFS. Never block the heartbeat on a scan.
        nonlocal count
        while not stop.is_set():
            total = 0
            for _, _, files in os.walk(folder):
                if stop.is_set():
                    return
                total += len(files)
            count = total
            stop.wait(interval)

    def report():
        if tar_path is None:
            detail = 'count pending' if count is None else f'{count:,} files (last scan)'
        else:
            size = tar_path.stat().st_size if tar_path.exists() else 0
            detail = f'{size / 2**20:,.1f} MiB of TAR written'
        free = shutil.disk_usage(folder).free / 2**30
        print(f'{label} +{time.monotonic()-start:.0f}s | {detail} | {free:.1f} GiB free', flush=True)

    print(f'Starting {label} (limit {timeout}s)', flush=True)
    with subprocess.Popen(command, stdin=subprocess.DEVNULL) as proc:
        worker = threading.Thread(target=sample, daemon=True) if tar_path is None else None
        try:
            if worker:
                worker.start()
            while True:
                remaining = timeout - (time.monotonic() - start)
                if remaining <= 0:
                    raise SystemExit(f'{label} timed out after {timeout}s')
                try:
                    result = proc.wait(timeout=min(interval, remaining))
                    break
                except subprocess.TimeoutExpired:
                    report()
        finally:
            stop.set()
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if worker and worker.is_alive():
                worker.join()
    if result:
        raise SystemExit(f'{label} failed with 7-Zip exit code {result}')
    if tar_path is not None:
        report()
    print(f'{label} completed in {time.monotonic()-start:.1f}s', flush=True)


def extract(archive, src, exe=None):
    exe = exe or seven_zip()
    if src.exists():
        raise SystemExit('Source already present. Refusing to overwrite it.')
    print(f'Extractor: {exe}', flush=True)
    with tempfile.TemporaryDirectory(dir=src.parent) as scratch:
        tmp = Path(scratch)
        unpack = tmp / 'out'
        unpack.mkdir()
        tar_path = tmp / archive.stem
        common = [exe, 'x', '-y', '-bd']
        run_stage(common + ['-txz', f'-o{tmp}', str(archive)], 'XZ to TAR', tmp, tar_path, 900)
        if not tar_path.is_file() or not tar_path.stat().st_size:
            raise SystemExit(f'7-Zip did not produce {tar_path.name}')
        run_stage(common + ['-ttar', f'-o{unpack}', str(tar_path)], 'TAR to files', unpack, None, 2700)
        tree = unpack / src.name
        if tree.is_symlink() or not (tree / 'mach').is_file():
            raise SystemExit('Expected Firefox source tree and mach were not extracted')
        if (tree / 'browser/config/version.txt').read_text().strip() != src.name.removeprefix('firefox-'):
            raise SystemExit('Extracted version mismatch')
        if src.exists():
            raise SystemExit('Source appeared during extraction. Refusing to overwrite it.')
        tree.rename(src)
    print('Source ready. Temporary TAR removed.', flush=True)
