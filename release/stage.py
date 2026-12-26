"""Run locally from a Kyora checkout. Never alter the original package."""
import hashlib, json, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parent
work = repo / '.firefox'
src = work / 'firefox-162.0.2'
base = 'kyora-0.1.0-alpha.1'
linux = base + '-linux-x86_64.tar.xz'
overlay = base + '-source-overlay.tar.xz'
policy = {'policies': {'DisableAppUpdate': True}}
def require(ok, msg):
    if not ok:
        raise SystemExit(msg)

def digest(p, alg='sha256'):
    with p.open('rb') as f:
        return hashlib.file_digest(f, alg).hexdigest()

def source(out, tmp):
    build = repo / 'build'
    expected, name = (build / 'firefox.sha512').read_text().split()
    require(name == 'firefox-162.0.2.source.tar.xz', 'Unexpected source name')
    require(digest(work / name, 'sha512') == expected, 'Upstream SHA-512 mismatch')
    tree = tmp / 'overlay'
    tree.mkdir()
    (tree / 'SOURCE.txt').write_text(
        'Extract the following archive, then copy browser/ over the browser/ directory inside firefox-162.0.2/.\n'
        'https://archive.mozilla.org/pub/firefox/releases/162.0.2/source/' + name +
        '\nSHA-512 ' + expected + '\nThe kyora/ directory contains editable inputs and build scripts.\n')
    paths = ['moz.configure','actors/moz.build','actors/AboutNewTabChild.sys.mjs',
             'base/content/overrides/app-license.html',
             'actors/KairoHomeChild.sys.mjs','actors/KairoHomeParent.sys.mjs',
             'components/DesktopActorRegistry.sys.mjs','components/newtab/AboutNewTabRedirector.sys.mjs',
             'app/profile/firefox.js','base/jar.mn','base/content/browser.xhtml',
             'base/content/aboutDialog.xhtml','base/content/kairo-chrome.css','base/content/kairo-accent.js']
    def copy(p, dest):
        require(p.is_file() and not p.is_symlink(), 'Invalid source input ' + str(p))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dest)
        dest.chmod(p.stat().st_mode & 0o755)
    for name in paths:
        copy(src/'browser'/name, tree/'browser'/name)
    brand = src/'browser/branding/kairo'
    require((brand/'configure.sh').is_file(), 'Missing branding')
    for p in brand.rglob('*'):
        if p.is_file():
            copy(p, tree/p.relative_to(src))
    copy(build/'apply-license.py', tree/'kyora/build/apply-license.py')
    # Include new icon inputs even before their first commit.
    for asset in ('orbit.ico', 'orbit-22.png', 'orbit-70.png', 'orbit-150.png'):
        copy(repo/'branding'/asset, tree/'kyora/branding'/asset)
    tracked = subprocess.check_output(['git','ls-files','-z','--','build','branding','home','native','artwork'],cwd=repo)
    for path in tracked.decode().split('\0'):
        if path:
            copy(repo/path,tree/'kyora'/path)
    for name in ['NOTICE.txt','MPL-2.0.txt']:
        copy(here/name,tree/name)
    files = sorted(p for p in tree.rglob('*') if p.is_file())
    for p in files:
        require(not any(part.startswith('.') or part=='__pycache__' for part in p.relative_to(tree).parts)
                and p.suffix.lower() not in {'.pem','.key','.pfx','.p12','.kdbx','.pyc'}, 'Review unexpected file '+str(p))
    with tarfile.open(out/overlay,'x:xz',preset=3) as tar:
        for p in files:
            tar.add(p, arcname=str(p.relative_to(tree)),recursive=False,filter=anonymous)
    print('Review the overlay before sharing, including artwork rights and any extra local edits.')

def anonymous(member):
    member.uid = member.gid = 0
    member.uname = member.gname = ''
    return member

def configure(app):
    cfg = app/'distribution/policies.json'
    cfg.parent.mkdir(exist_ok=True)
    require(not cfg.is_symlink() and not cfg.parent.is_symlink(), 'Unexpected policy link')
    data = json.loads(cfg.read_text()) if cfg.exists() else {'policies':{}}
    rules = data['policies']
    require(not any(k in rules for k in ['AppUpdateURL','AppAutoUpdate','ManualAppUpdateOnly','BackgroundAppUpdate']), 'Review conflicting update policy')
    rules.update(policy['policies'])
    cfg.write_text(json.dumps(data,indent=2)+'\n')
    for name in ['NOTICE.txt','MPL-2.0.txt']:
        dest = app/('KYORA-'+name)
        require(not dest.exists() and not dest.is_symlink(), 'Notice already exists')
        shutil.copyfile(here/name,dest)

def stage(folder, windows=None):
    folder = folder.resolve()
    original = folder/linux
    parts = (folder/(linux+'.sha256')).read_text().split()
    require(parts == [digest(original),linux], 'Original archive/checksum mismatch')
    out = Path(tempfile.mkdtemp(prefix='candidate-',dir=folder))
    print('Candidate directory:',out,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        with tarfile.open(original,'r:xz') as tar:
            tar.extractall(tmp,filter='data')
        app = tmp/'kyora'
        require(app.is_dir() and not app.is_symlink() and (app/'kyora').is_file(),'Missing kyora/kyora')
        configure(app)
        with tarfile.open(out/linux,'x:xz',preset=4) as tar:
            tar.add(app,arcname='kyora',filter=anonymous)
        source(out,tmp)
        if windows:
            require((windows/'kyora.exe').is_file(),'Point to the Windows directory containing kyora.exe')
            require(not any(p.is_symlink() for p in windows.rglob('*')), 'Unexpected Windows symlink')
            win = tmp/'win/kyora'
            shutil.copytree(windows,win)
            configure(win)
            shutil.make_archive(str(out/(base+'-windows-x64')),'zip',win.parent,'kyora')
    for p in sorted(out.iterdir()):
        (out/(p.name+'.sha256')).write_text(digest(p)+'  '+p.name+'\n')
    print("Staged. Test the new archive and review source before signing.")
    print(out)

if __name__=='__main__':
    require(len(sys.argv) in (2,3),'Usage: python3 release/stage.py RELEASE_FOLDER [CLEAN_WINDOWS_BIN]')
    stage(*map(Path,sys.argv[1:]))
