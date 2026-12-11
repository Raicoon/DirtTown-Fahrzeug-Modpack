import os,json,hashlib,zipfile,subprocess,tempfile
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack'
MAIN='831bde81ac04de131e3204982b1078932f43a9b4'
INSTALLER_SHA='ec358a70808dfba0719fe4ce54f560aa3d12ee9afd6f8d18341c661aad555c0f'
ARTIFACT_SHA='542ffc58bf61e591d07d9f8b37613d8773127a22f08bda45f6198b81663bdf48'
ARTIFACT_ID=16505847051
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert api('actions/runs/48755091661')['conclusion']=='success'
artifact=api('actions/artifacts/'+str(ARTIFACT_ID))
assert artifact['workflow_run']['id']==48755091661 and not artifact['expired']
root=Path(tempfile.mkdtemp(prefix='hauler-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/'+str(ARTIFACT_ID)+'/zip'],check=True,capture_output=True)
archive=root/'verified.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Komplettpaket-1.3.1-Setup.exe','DirtTown-Komplettpaket-1.3.1-Source.zip','installer-tests.txt','SHA256SUMS.txt','validation.json','LIESMICH.txt','ModManifest.json'}
with zipfile.ZipFile(archive) as z:
 assert set(z.namelist())==expected
 z.extractall(root)
installer=root/'DirtTown-Komplettpaket-1.3.1-Setup.exe';assert sha(installer)==INSTALLER_SHA
validation=json.loads((root/'validation.json').read_text())
assert validation['installer_sha256']==INSTALLER_SHA and validation['installer_tests']=='PASS'
assert len(validation['changed_vs_1_3_0'])==4 and validation['other_payload_resources_identical']==32 and validation['native_resources_preserved']==787
assert validation['max_model_yz_error_m']<3e-6 and validation['bed_length_scale']==1 and validation['nominal_bed_volume_scale']==1.25
tests=(root/'installer-tests.txt').read_text(encoding='utf-8-sig')
assert 'ALL TESTS PASSED' in tests and 'Actual 1.3.0 -> 1.3.1 upgrade' in tests and 'FAIL:' not in tests
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['GameBuild']=='27290801' and spec['Version']=='1.3.1' and len(spec['Files'])==36
assert spec['PreviousPackSha256']=='b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446'
assert spec['ModdedPackSha256']==validation['target_sha256']
source=zipfile.ZipFile(root/'DirtTown-Komplettpaket-1.3.1-Source.zip')
assert '1.3.1.0' in source.read('Setup.cs').decode()
assert 'WIDTH=1.25' in source.read('hauler.py').decode() and 'LENGTH=1.0' in source.read('hauler.py').decode()
work=Path(os.environ['GITHUB_WORKSPACE'])
notes=(work/'development/Release-Notes-1.3.1.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets));assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Concurrent main edit; stop'
files={
'README.md':(work/'development/README-1.3.1.md').read_text(),
'CHANGELOG.md':'# Changelog\n\n## 1.3.1 — Hauler unloading geometry\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),
'src/Setup.cs':source.read('Setup.cs').decode(),
'src/InstallerTests.cs':source.read('InstallerTests.cs').decode(),
'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode(),
'src/generators/hauler.py':source.read('hauler.py').decode(),
'src/Fix-Hauler-131.py':source.read('Fix-Hauler-131.py').decode(),
'src/resources/ModManifest.json':(root/'ModManifest.json').read_text(),
'src/resources/LIESMICH.txt':(root/'LIESMICH.txt').read_text(),
'src/BUILD.md':(work/'src/BUILD.md').read_text().replace('Version 1.3.0','Version 1.3.1').replace('the 1.3.0 release EXE','the 1.3.1 release EXE').replace('DirtTown-Komplettpaket-1.3.0-Setup.exe','DirtTown-Komplettpaket-1.3.1-Setup.exe')+'\nThe 1.3.1 correction source is Fix-Hauler-131.py. It reuses the 1.3.0 payload unchanged except for four hauler resources. The former build_update.py documents the earlier 1.3.0 rebase and is historical; use the current embedded payload for a C# installer rebuild.\n'
}
for name in ['SHA256SUMS.txt','installer-tests.txt','validation.json','ModManifest.json','Release-Notes.md']:
 files['releases/v1.3.1/'+name]=(root/name).read_text(encoding='utf-8-sig')
files['releases/v1.3.1/build-receipt.json']=json.dumps({'build_run':48755091661,'artifact_id':ARTIFACT_ID,'artifact_sha256':ARTIFACT_SHA,'installer_sha256':INSTALLER_SHA,'live_unloading_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Correct hauler bed unloading geometry in complete pack 1.3.1','tree':tree['sha'],'parents':[MAIN]})
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.3.1','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town Vehicle Upgrade Pack 1.3.1 — Hauler correction','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.3.1','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.3.1','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.3.1');asset=next(a for a in release['assets'] if a['name']==installer.name)
assert asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size and not release['draft']
assert api('git/ref/tags/v1.3.1')['object']['sha']==commit['sha']
print(json.dumps({'release':release['html_url'],'commit':commit['sha'],'installer':asset['browser_download_url'],'sha256':INSTALLER_SHA},indent=2))
