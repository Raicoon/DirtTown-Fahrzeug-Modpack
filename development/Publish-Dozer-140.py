import os,json,hashlib,zipfile,subprocess,tempfile,urllib.request
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack'
MAIN='7cd1c0cd7424c4271e957b757f5eff411a1a3a72';INSTALLER_SHA='8df26a4265468ce5bba16f6354eb139ecfb52994e60e1877bb0369f4bf82b172';ARTIFACT_SHA='aba90cfc54fe895cd5b6edde45a2a5cd1dccfbfeec8e96fa396308d1835f38af';ARTIFACT_ID=16682395024;RUN=49127323148
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert api('actions/runs/'+str(RUN))['conclusion']=='success'
artifact=api('actions/artifacts/'+str(ARTIFACT_ID))
assert artifact['workflow_run']['id']==RUN and not artifact['expired'] and artifact['digest']=='sha256:'+ARTIFACT_SHA
root=Path(tempfile.mkdtemp(prefix='dozer-140-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/'+str(ARTIFACT_ID)+'/zip'],check=True,capture_output=True)
archive=root/'verified.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Komplettpaket-1.4.0-Setup.exe','DirtTown-Komplettpaket-1.4.0-Source.zip','installer-tests.txt','ui-tests.txt','Installer-Details.png','Alle-Aenderungen.txt','ModManifest.json','Aenderungen.json','validation.json','SHA256SUMS.txt'}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==10 and set(z.namelist())==expected;z.extractall(root)
installer=root/'DirtTown-Komplettpaket-1.4.0-Setup.exe';assert sha(installer)==INSTALLER_SHA
v=json.loads((root/'validation.json').read_text())
assert v['version']=='1.4.0' and v['installer_sha256']==INSTALLER_SHA and v['installer_tests']==v['ui_tests']=='PASS'
assert v['changed_resources']==['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml']
assert v['other_payload_resources_identical']==32 and v['native_resources_preserved']==787
assert v['power_kw']==810 and v['rimpull_kn']==1620 and v['blade_width_m']==7 and v['blade_height_m']==2.5
assert v['masses_unchanged'] and v['terrain_constants_unchanged'] and v['heading_helper'] is False
assert abs(v['model']['cutting_edge_world_z_before']-v['model']['cutting_edge_world_z_after'])<4e-6
assert abs(v['track_width_m']-1.17936)<1e-9 and v['model']['non_target_vertices_identical']
tests=(root/'installer-tests.txt').read_text(encoding='utf-8-sig')
assert 'ALL TESTS PASSED' in tests and '1.3.1 / Installer 1.3.2 -> 1.4.0' in tests and 'FAIL:' not in tests
assert 'FAIL:' not in (root/'ui-tests.txt').read_text(encoding='utf-8-sig')
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['GameBuild']=='27290801' and spec['Version']=='1.4.0' and len(spec['Files'])==36
assert spec['PreviousPackSha256']==v['previous_sha256']=='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d'
assert spec['ModdedPackSha256']==v['target_sha256']
details=json.loads((root/'Aenderungen.json').read_text());source=zipfile.ZipFile(root/'DirtTown-Komplettpaket-1.4.0-Source.zip')
assert '1.4.0.0' in source.read('Setup.cs').decode()
assert details['FullText']==(root/'Alle-Aenderungen.txt').read_text(encoding='utf-8-sig')
work=Path(os.environ['GITHUB_WORKSPACE']);notes=(work/'development/Release-Notes-1.4.0.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets));assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Concurrent main edit; stop'
readme=(work/'README.md').read_text()
readme=readme.replace('Current installer: 1.3.2 · Vehicle data: 1.3.1','Current installer: 1.4.0 · Vehicle data: 1.4.0').replace('/v1.3.2','/v1.4.0').replace('DirtTown-Komplettpaket-1.3.2-Setup.exe','DirtTown-Komplettpaket-1.4.0-Setup.exe')
readme='\n\n'.join(p for p in readme.split('\n\n') if not p.startswith('**Compatibility rechecked on 13 December'))
readme=readme.replace('## Read every change inside the EXE','## New in 1.4.0\n\nOnly the bulldozer changes: 810 kW (+80%), 1,620 kN configured maximum pull (+80%), a 7.00 × 2.50 m blade and 30% wider tracks at the previous mass. The model cutting edge keeps its previous height. Wider tracks target lower ground pressure; actual rut depth and handling still need an in-game check. All other upgrades stay included.\n\n## Read every change inside the EXE')
readme=readme.replace('101 summary entries and 1,604 technical configuration changes',str(len(details['Sections'][0]['Rows']))+' summary entries and '+str(len(details['Technical']))+' technical configuration changes')
readme=readme.replace('Installer 1.3.2 contains exactly the same vehicle data as 1.3.1. Existing 1.3.1 users do not need to reinstall just to read the details. This is an interface/documentation update.','Installer 1.4.0 includes the new dozer values. Existing 1.3.1 / 1.3.2 users should run the installer to apply them; the other vehicle upgrades remain unchanged.')
readme=readme.replace('5.10 × 2.00 m blade','7.00 × 2.50 m blade, 810 kW and wider tracks')
readme=readme.replace('vehicle data version (1.3.1 in installer 1.3.2)','vehicle data version (1.4.0)')
start=readme.index('## Tested scope');end=readme.index('## Source and build',start)
readme=readme[:start]+'## Tested scope\n\nAutomated checks passed for the new model dimensions, retained cutting-edge height, track geometry, collision/LOD references, unchanged other resources, installation, real update from 1.3.1 / installer 1.3.2, repeated operations, exact original restoration and installer guards. UI filtering and export-text checks passed.\n\nIn-game sinking, rut depth, road damage, actual pushing, steering under load and two-PC multiplayer have not been tested for 1.4.0. Nominal contact-pressure figures are geometric estimates. Stability tuning does not prevent every rollover; complete hauler unloading remains unconfirmed.\n\n'+readme[end:]
buildnotes='# Build notes\n\nVersion 1.4.0 targets Steam Build 27290801. Only four dozer payload files change; the other 32 payload files and 787 unrelated native resources are unchanged.\n\nFor an installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.0 EXE into src/resources using Assembly.GetManifestResourceStream, without running its entry point. Run src/Build-Setup.ps1. The source ZIP contains the exact generated C# source and detail data. Recompilation is not claimed byte-identical.\n\nsrc/Build-Dozer-140.py documents the new geometry pipeline. It expects the Windows development checkout and private native fixture under RUNNER_TEMP/Dozer140 via the protected receiver. The native archive and game executable are verified by SHA-256 and are not distributed. The old src/build_update.py and generators document earlier rebases and are not standalone 1.4.0 end-user commands.\n\nThe current pipeline starts from the verified public 1.3.2 payload, enlarges the blade around its prior lowest plane, widens track/shoe geometry and physics contact width, updates matching collision/LOD references, regenerates the canonical archive, and runs isolated install/upgrade/restore and UI checks. Personal binding files are preserved. No automatic heading helper is included.\n\nSee releases/v1.4.0/validation.json, installer-tests.txt and ui-tests.txt for the checked scope. Native handling, sinking/ruts and multiplayer remain untested. Target archive SHA-256: '+v['target_sha256']+'.\n'
files={'README.md':readme,'CHANGELOG.md':'# Changelog\n\n## 1.4.0 — Bulldozer power, blade and tracks\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),'src/Setup.cs':source.read('Setup.cs').decode(),'src/InstallerTests.cs':source.read('InstallerTests.cs').decode(),'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode(),'src/Build-Dozer-140.py':source.read('Build-Dozer-140.py').decode(),'src/resources/ModManifest.json':(root/'ModManifest.json').read_text(),'src/resources/Aenderungen.json':(root/'Aenderungen.json').read_text(),'src/resources/LIESMICH.txt':details['FullText'],'src/BUILD.md':buildnotes}
for n in ['Release-Notes.md','validation.json','installer-tests.txt','ui-tests.txt','ModManifest.json','SHA256SUMS.txt']:files['releases/v1.4.0/'+n]=(root/n).read_text(encoding='utf-8-sig')
files['releases/v1.4.0/build-receipt.json']=json.dumps({'build_run':RUN,'artifact_id':ARTIFACT_ID,'artifact_sha256':ARTIFACT_SHA,'installer_sha256':INSTALLER_SHA,'version':'1.4.0','changed_payload_files':4,'other_payload_files_identical':32,'native_resources_preserved':787,'live_gameplay_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Upgrade only the dozer: 810 kW, 7m blade and wider tracks in 1.4.0','tree':tree['sha'],'parents':[MAIN]})
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.4.0','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town Vehicle Upgrade Pack 1.4.0 — Bulldozer Upgrade','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.4.0','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.4.0','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.4.0');asset=next(a for a in release['assets'] if a['name']==installer.name)
assert len(release['assets'])==11 and asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size and not release['draft']
assert api('git/ref/tags/v1.4.0')['object']['sha']==commit['sha']
with urllib.request.urlopen(asset['browser_download_url'],timeout=60) as response:assert hashlib.sha256(response.read()).hexdigest()==INSTALLER_SHA
print('PUBLIC_EXE_DOWNLOAD_VERIFIED')
print(json.dumps({'release':release['html_url'],'commit':commit['sha'],'installer':asset['browser_download_url'],'sha256':INSTALLER_SHA},indent=2))
