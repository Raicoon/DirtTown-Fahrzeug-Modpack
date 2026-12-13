import os,json,hashlib,zipfile,subprocess,tempfile,urllib.request
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack';MAIN='c339df3238763fb82d66873f6d194f2e7c597e0c';INSTALLER_SHA='764f19be28bc15392110e7484b85ad7023a2492361981717868922d2717a5fa6';ARTIFACT_SHA='21b4cdf883b883af1dabb6d3ac315688ce9d3b0d10777652fd77525a13d847ef';ARTIFACT_ID=16682571347;RUN=49128595514
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert api('actions/runs/'+str(RUN))['conclusion']=='success'
artifact=api('actions/artifacts/'+str(ARTIFACT_ID));assert not artifact['expired'] and artifact['workflow_run']['id']==RUN and artifact['digest']=='sha256:'+ARTIFACT_SHA
root=Path(tempfile.mkdtemp(prefix='dozer-only-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/'+str(ARTIFACT_ID)+'/zip'],check=True,capture_output=True)
archive=root/'verified.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Nur-Bulldozer-1.4.1-Setup.exe','DirtTown-Nur-Bulldozer-1.4.1-Source.zip','installer-tests.txt','ui-tests.txt','Installer-Uebersicht.png','Alle-Aenderungen.txt','ModManifest.json','Aenderungen.json','native-resources.json','validation.json','SHA256SUMS.txt'}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==11 and set(z.namelist())==expected;z.extractall(root)
installer=root/'DirtTown-Nur-Bulldozer-1.4.1-Setup.exe';assert sha(installer)==INSTALLER_SHA
v=json.loads((root/'validation.json').read_text())
assert v['version']=='1.4.1' and v['installer_sha256']==INSTALLER_SHA and v['installer_tests']==v['ui_tests']=='PASS'
assert v['payload_files']==5 and v['non_dozer_native_resources']==818 and v['dynamite_native'] and v['all_other_vehicles_native'] and v['dozer_payload_identical_to_1_4_0'] and v['ui_utf8_text_checked']
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['Id']=='tk-dozer-only' and spec['Version']=='1.4.1' and spec['GameBuild']=='27290801'
names=['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml','machines/dozer_rig.toml']
assert sorted(f['Name'] for f in spec['Files'])==names and spec['ModdedPackSha256']==v['target_sha256']
assert spec['PreviousPackSha256']=='f60694e46f83401f4a431f94c9dbf0a0d2a85f4e32aa76c9c8ba7d0bd96c3369'
native=json.loads((root/'native-resources.json').read_text());assert len(native)==818 and not set(names)&{r['name'] for r in native}
assert 'rock.toml' in {r['name'] for r in native}
tests=(root/'installer-tests.txt').read_text(encoding='utf-8-sig')
assert 'ALL TESTS PASSED' in tests and 'Complete pack 1.4.0 -> dozer-only 1.4.1' in tests and 'FAIL:' not in tests
details=json.loads((root/'Aenderungen.json').read_text())
assert details['FullText']==(root/'Alle-Aenderungen.txt').read_text(encoding='utf-8-sig') and 'ALLE ANDEREN SPIELDATEN BLEIBEN ORIGINAL' in details['Overview']
source=zipfile.ZipFile(root/'DirtTown-Nur-Bulldozer-1.4.1-Source.zip')
s=source.read('Setup.cs').decode()
assert 'AssemblyVersion("1.4.1.0")' in s and 'result.Files.Length != 5' in s and '"Übersicht"' in s and 'Änderungen ansehen' in s
assert 'technicalFilter.Text="drive.power"' in s
work=Path(os.environ['GITHUB_WORKSPACE']);notes=(work/'development/Release-Notes-1.4.1.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets));assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Concurrent main edit; stop'
buildnotes='# Build notes — Bulldozer only 1.4.1\n\nTargets Dirt Town Steam Build 27290801. The active payload is exactly five dozer files, byte-identical to their 1.4.0 versions. All 818 other archive resources use the verified native bytes, including every other vehicle and dynamite.\n\nFor a C# installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.1 EXE into src/resources using Assembly.GetManifestResourceStream without running the entry point, then run src/Build-Setup.ps1. The source ZIP contains the generated C# source and detail data; byte-identical recompilation is not claimed.\n\nsrc/Build-Dozer-Only-141.py documents the new protected Windows build pipeline. It expects the development checkout and private native fixture under RUNNER_TEMP/OnlyDozer141. It imports the earlier Build-Dozer-140.py for its TOML comparison utility, alongside archive.py and asset_helpers.py; those remain in this repository. Historical generation scripts are not active end-user mods. Native original archives/executables and private saves are not distributed.\n\nThe installer reconstructs the native prefix from a recognized original/complete-pack archive before applying the five-file dozer payload. It uses the existing build-specific native backup, validates all hashes, and can restore the exact original. The embedded manifest is tk-dozer-only, with an explicit five-file allow-list. Personal saves and bindings are preserved.\n\nReadback, actual full-pack-to-dozer-only conversion, install/repeat/restore, guards, UI filters and UTF-8 labels passed isolated checks. Native driving, sinking and two-PC multiplayer remain untested. Target archive SHA-256: '+v['target_sha256']+'.\n'
files={'README.md':(work/'development/README-1.4.1.md').read_text(),'CHANGELOG.md':'# Changelog\n\n## 1.4.1 — Only the bulldozer; everything else stock\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),'src/Setup.cs':s,'src/InstallerTests.cs':source.read('InstallerTests.cs').decode(),'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode(),'src/Build-Dozer-Only-141.py':source.read('Build-Dozer-Only-141.py').decode(),'src/resources/ModManifest.json':(root/'ModManifest.json').read_text(),'src/resources/Aenderungen.json':(root/'Aenderungen.json').read_text(),'src/resources/LIESMICH.txt':details['FullText'],'src/BUILD.md':buildnotes}
for n in ['Release-Notes.md','validation.json','installer-tests.txt','ui-tests.txt','ModManifest.json','SHA256SUMS.txt','native-resources.json']:files['releases/v1.4.1/'+n]=(root/n).read_text(encoding='utf-8-sig')
files['releases/v1.4.1/build-receipt.json']=json.dumps({'build_run':RUN,'artifact_id':ARTIFACT_ID,'artifact_sha256':ARTIFACT_SHA,'installer_sha256':INSTALLER_SHA,'version':'1.4.1','scope':'bulldozer only','payload_files':5,'non_dozer_resources_native':818,'previous_full_pack_conversion_tested':True,'live_gameplay_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Ship bulldozer-only 1.4.1 and restore all other vehicle and dynamite data to stock','tree':tree['sha'],'parents':[MAIN]})
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.4.1','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town 1.4.1 — Bulldozer Only / Everything Else Stock','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.4.1','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.4.1','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.4.1');asset=next(a for a in release['assets'] if a['name']==installer.name)
assert len(release['assets'])==12 and not release['draft'] and asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size
assert api('git/ref/tags/v1.4.1')['object']['sha']==commit['sha']
with urllib.request.urlopen(asset['browser_download_url'],timeout=60) as response:assert hashlib.sha256(response.read()).hexdigest()==INSTALLER_SHA
previous=api('releases/tags/v1.4.0');notice='**For the bulldozer-only package with all other vehicles and dynamite stock, use [1.4.1](https://github.com/'+REPO+'/releases/tag/v1.4.1). This older 1.4.0 release is the complete multi-vehicle pack.**\n\n'
if not previous['body'].startswith(notice):
 oldnotes=root/'Old-release-notice.md';oldnotes.write_text(notice+previous['body'])
 subprocess.run(['gh','release','edit','v1.4.0','--repo',REPO,'--notes-file',str(oldnotes)],check=True)
print('PUBLIC_EXE_DOWNLOAD_VERIFIED')
print(json.dumps({'release':release['html_url'],'installer':asset['browser_download_url'],'commit':commit['sha'],'sha256':INSTALLER_SHA},indent=2))
