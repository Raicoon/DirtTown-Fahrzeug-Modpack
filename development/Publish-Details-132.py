import os,json,hashlib,zipfile,subprocess,tempfile
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack'
MAIN='17cfe1d8317e29bf8fc9d465ccaf4654500b78b2'
INSTALLER_SHA='e98cb38618d95b32d55c1f96fdbb4da583b22aab6f6a7cb1f48940b45f1655f7'
ARTIFACT_SHA='b1aaede0febe6a903c31a27fb6b18d797c041ea87d9f47efcd25fffe31884606'
ARTIFACT_ID=16511150524
RUN=48759658314
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert api('actions/runs/'+str(RUN))['conclusion']=='success'
artifact=api('actions/artifacts/'+str(ARTIFACT_ID))
assert artifact['workflow_run']['id']==RUN and not artifact['expired']
assert artifact['digest']=='sha256:'+ARTIFACT_SHA
root=Path(tempfile.mkdtemp(prefix='detailed-installer-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/'+str(ARTIFACT_ID)+'/zip'],check=True,capture_output=True)
archive=root/'verified.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Komplettpaket-1.3.2-Setup.exe','DirtTown-Komplettpaket-1.3.2-Source.zip','Alle-Aenderungen.txt','Aenderungen.json','ModManifest.json','ui-tests.txt','Installer-Uebersicht.png','Installer-Details.png','validation.json','SHA256SUMS.txt'}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==10 and set(z.namelist())==expected
 z.extractall(root)
installer=root/'DirtTown-Komplettpaket-1.3.2-Setup.exe';assert sha(installer)==INSTALLER_SHA and installer.stat().st_size==14481920
validation=json.loads((root/'validation.json').read_text())
assert validation['installer_sha256']==INSTALLER_SHA and validation['ui_tests']=='PASS'
assert validation['installer_version']=='1.3.2' and validation['vehicle_data_version']=='1.3.1'
assert validation['install_restore_core_identical'] and validation['payload_and_manifest_identical']
assert validation['new_gameplay_changes'] is False
assert validation['curated_rows']==101 and validation['technical_changed_values']==1604
assert validation['payload_zip_sha256']=='9738df4afa0ed7c56ca35fb8404c72ae5f40fb432f059e4bae02ff79d9d6350a'
assert validation['manifest_sha256']=='d1532d8f4aac982cfce6daa0a794baae3ee47395996332ea3dcc08addf53f7db'
assert sha(root/'ModManifest.json')==validation['manifest_sha256']
tests=(root/'ui-tests.txt').read_text(encoding='utf-8-sig')
assert tests.count('PASS:')==3 and 'FAIL:' not in tests
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['GameBuild']=='27290801' and spec['Version']=='1.3.1' and len(spec['Files'])==36
assert spec['ModdedPackSha256']==validation['target_archive_sha256']=='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d'
details=json.loads((root/'Aenderungen.json').read_text())
assert len(details['Technical'])==1604 and len(details['Sections'])==9
assert (root/'Alle-Aenderungen.txt').read_text(encoding='utf-8-sig')==details['FullText']
source=zipfile.ZipFile(root/'DirtTown-Komplettpaket-1.3.2-Source.zip')
assert '1.3.2.0' in source.read('Setup.cs').decode()
assert '/codepage:65001' in source.read('Build-Setup.ps1').decode()
work=Path(os.environ['GITHUB_WORKSPACE'])
assert source.read('Setup.cs')==(work/'src/Setup.cs').read_bytes()
assert source.read('Aenderungen.json')==(root/'Aenderungen.json').read_bytes()
assert json.loads((work/'src/resources/ModManifest.json').read_text(encoding='utf-8-sig'))==spec  # Git text line endings may differ; embedded raw hash checked above
old=(work/'src/Setup-1.3.1.cs.txt').read_text()
new=source.read('Setup.cs').decode().replace('\r\n','\n')
assert old[old.index('    internal static class Core'):old.index('    internal sealed class SetupForm')]==new[new.index('    internal static class Core'):new.index('    public sealed class DetailRow')]
notes=(work/'development/Release-Notes-1.3.2.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets));assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Concurrent main edit; stop'
existing=subprocess.run(['gh','api','repos/'+REPO+'/releases/tags/v1.3.2'],capture_output=True,text=True)
assert existing.returncode!=0 and '404' in existing.stderr,'Release already exists or could not verify absence'
files={
'README.md':(work/'development/README-1.3.2.md').read_text(),
'CHANGELOG.md':'# Changelog\n\n## 1.3.2 — Detailed installer\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),
'src/Setup.cs':source.read('Setup.cs').decode(),
'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode(),
'src/resources/Aenderungen.json':(root/'Aenderungen.json').read_text(),
'src/resources/LIESMICH.txt':details['FullText'],
'src/BUILD.md':(work/'development/BUILD-1.3.2.md').read_text()
}
for name in ['SHA256SUMS.txt','ui-tests.txt','validation.json','Release-Notes.md']:
 files['releases/v1.3.2/'+name]=(root/name).read_text(encoding='utf-8-sig')
files['releases/v1.3.2/build-receipt.json']=json.dumps({'build_run':RUN,'build_commit':'70a3c449f62a66330449353343693646e275934d','artifact_id':ARTIFACT_ID,'artifact_sha256':ARTIFACT_SHA,'installer_sha256':INSTALLER_SHA,'installer_version':'1.3.2','vehicle_data_version':'1.3.1','new_gameplay_changes':False,'ui_tests':'PASS','install_restore_core_identical':True,'payload_and_manifest_identical':True,'installation_tests_rerun':False,'live_gameplay_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Show detailed before-and-after upgrades in installer 1.3.2','tree':tree['sha'],'parents':[MAIN]})
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.3.2','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town Vehicle Upgrade Pack — Detailed Installer 1.3.2','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.3.2','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.3.2','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.3.2');asset=next(a for a in release['assets'] if a['name']==installer.name)
assert len(release['assets'])==11 and asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size
assert not release['draft'] and release['prerelease']
assert api('git/ref/tags/v1.3.2')['object']['sha']==commit['sha']
print(json.dumps({'release':release['html_url'],'commit':commit['sha'],'installer':asset['browser_download_url'],'sha256':INSTALLER_SHA,'assets':len(release['assets'])},indent=2))
