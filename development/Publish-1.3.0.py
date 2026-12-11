"""Publish only the verified vehicle update deliverables, never the supplied original game."""
import os,json,hashlib,zipfile,subprocess,tempfile
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack'
MAIN='a403f1c55bd2b3f12c1aabcd909a2a84e46946f5'
INSTALLER_SHA='7685d20dca9a70450990953518a01abf262effee2d75fd6d22d0d5edff3f3260'
ARTIFACT_SHA='774666fdbb5d5920254b4faa784600d93abc0b6785bc2a2f01d3ea2fbf18972f'
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
run=api('actions/runs/48749986845');assert run['conclusion']=='success'
artifact=api('actions/artifacts/16503328677')
assert artifact['workflow_run']['id']==48749986845 and not artifact['expired']
root=Path(tempfile.mkdtemp(prefix='vehicle-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/16503328677/zip'],check=True,capture_output=True)
archive=root/'verified-artifact.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Komplettpaket-1.3.0-Setup.exe','DirtTown-Komplettpaket-1.3.0-Source.zip','installer-tests.txt','SHA256SUMS.txt','validation.json','LIESMICH.txt','ModManifest.json'}
with zipfile.ZipFile(archive) as z:
 assert set(z.namelist())==expected
 z.extractall(root)
installer=root/'DirtTown-Komplettpaket-1.3.0-Setup.exe'
assert sha(installer)==INSTALLER_SHA
validation=json.loads((root/'validation.json').read_text())
assert validation['installer_sha256']==INSTALLER_SHA and validation['installer_tests']=='PASS'
assert validation['changed_resources']==36 and validation['total_resources']==823
tests=(root/'installer-tests.txt').read_text(encoding='utf-8-sig')
assert 'ALL TESTS PASSED' in tests and 'FAIL:' not in tests
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['GameBuild']=='27290801' and spec['Version']=='1.3.0' and len(spec['Files'])==36
assert spec['ExeSha256']=='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
assert spec['ModdedPackSha256']==validation['target_sha256']
source=zipfile.ZipFile(root/'DirtTown-Komplettpaket-1.3.0-Source.zip')
assert 'Files.Length != 36' in source.read('Setup.cs').decode()
assert 'TK-Komplettpaket-Backup-27290801' in source.read('Setup.cs').decode()
work=Path(os.environ['GITHUB_WORKSPACE'])
notes=(work/'development/Release-Notes-1.3.0.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets))
assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Main changed; stop for review'
files={
 'README.md':(work/'development/README-1.3.0.md').read_text(),
 'CHANGELOG.md':'# Changelog\n\n## 1.3.0 — Build 27290801\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),
 'src/BUILD.md':(work/'development/BUILD-1.3.0.md').read_text(),
 'src/Setup.cs':source.read('Setup.cs').decode(),
 'src/InstallerTests.cs':source.read('InstallerTests.cs').decode(),
 'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode().replace('1.2.1','1.3.0'),
 'src/build_update.py':source.read('Rebase-27290801.py').decode(),
 'src/resources/ModManifest.json':(root/'ModManifest.json').read_text(),
 'src/resources/LIESMICH.txt':(root/'LIESMICH.txt').read_text(),
}
# Keep archive-reader identities explicit for both inspected builds.
reader=source.read('python/archive.py').decode()
reader=reader.replace("hashlib.sha256(data).hexdigest() != '7de2c8575898322ab337147cba25dfff372b83295862123b93fe945a0c8ca140'","hashlib.sha256(data).hexdigest() not in {'7de2c8575898322ab337147cba25dfff372b83295862123b93fe945a0c8ca140', '669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'}")
reader=reader.replace('This reader supports Steam build 27184849 only.','This reader supports the inspected Steam builds 27184849 and 27290801 only.')
files['src/archive.py']=reader
for name in ['SHA256SUMS.txt','installer-tests.txt','validation.json','ModManifest.json','Release-Notes.md']:
 files['releases/v1.3.0/'+name]=(root/name).read_text(encoding='utf-8-sig')
files['releases/v1.3.0/build-receipt.json']=json.dumps({'build_run':48749986845,'artifact_id':16503328677,'artifact_sha256':ARTIFACT_SHA,'rebase_source_blob':'9b0b9169cb8a5e62fdc7c1312ba15f36c5c5d2a9','installer_sha256':INSTALLER_SHA,'gameplay_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Update complete vehicle pack 1.3.0 for Dirt Town build 27290801','tree':tree['sha'],'parents':[MAIN]})
# Fast-forward only; a concurrent edit causes failure rather than overwrite.
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.3.0','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town Vehicle Upgrade Pack 1.3.0 — Build 27290801','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.3.0','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.3.0','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.3.0')
asset=next(a for a in release['assets'] if a['name']==installer.name)
assert asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size
assert not release['draft'] and api('git/ref/tags/v1.3.0')['object']['sha']==commit['sha']
print(json.dumps({'release':release['html_url'],'commit':commit['sha'],'installer':asset['browser_download_url'],'sha256':INSTALLER_SHA},indent=2))
