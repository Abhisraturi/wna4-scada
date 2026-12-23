"""Build the generic Windows ZIP and optionally a separate site copy."""
from pathlib import Path
import subprocess, sys, hashlib, zipfile, os, tempfile, json, ipaddress

root=Path(__file__).resolve().parent
os.chdir(root)
def run(*args,**kwargs):
    subprocess.run(args,check=True,**kwargs)

if sys.platform!='win32' or sys.maxsize<=2**32:
    raise SystemExit('Use 64-bit Python on Windows')
run(sys.executable,'-B','build.py')
assets=['Analyser.html','read-tags.json','tag-map.json']
options=[v for name in assets for v in ('--add-data',name+';.')]
run(sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--console','--noupx','--log-level','WARN','--name','WNA4',*options,'live.py')
exe=root/'dist'/'WNA4.exe'
def package(name,site=False):
    path=exe.parent/(name+'.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.write(exe,exe.name)
        archive.write('DEPLOY.txt')
        archive.write(Path(sys.base_prefix)/'LICENSE.txt','Python-LICENSE.txt')
        if site:
            address=ipaddress.IPv4Address(json.loads(Path('site-defaults.json').read_text())['analyser_ip'])
            archive.writestr('site-defaults.json',json.dumps({'analyser_ip':str(address)}))
    with tempfile.TemporaryDirectory() as temp:
        with zipfile.ZipFile(path) as archive:
            archive.extractall(temp)
        run(str(Path(temp)/exe.name),'--self-test',cwd=temp,env=dict(os.environ,LOCALAPPDATA=temp),timeout=60)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix('.zip.sha256').write_text(digest+'  '+path.name+'\n')
    print(path,digest)
package('WNA4-Windows-x64')
if '--site' in sys.argv:
    package('WNA4-Customer-x64',True)
