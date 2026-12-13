import os,json,hashlib,zipfile,subprocess,tempfile,urllib.request
from pathlib import Path
REPO='Raicoon/DirtTown-Fahrzeug-Modpack';MAIN='ac86ab046139d1a5b7f39582a1875f3d1cdb6b15';INSTALLER_SHA='736d7bc953c0e6fab4c83b7bae3d5ea797828abcda523e3b99015698df39327e';ARTIFACT_SHA='c943df32d7afaf32fa39f3ddf7a3593c708b5575f30513784a8893eae1ced630';ARTIFACT_ID=16687687488;RUN=49140875375
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/'+REPO+'/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert api('actions/runs/'+str(RUN))['conclusion']=='success'
artifact=api('actions/artifacts/'+str(ARTIFACT_ID));assert not artifact['expired'] and artifact['workflow_run']['id']==RUN and artifact['digest']=='sha256:'+ARTIFACT_SHA
root=Path(tempfile.mkdtemp(prefix='dozer-only-release-'))
p=subprocess.run(['gh','api','repos/'+REPO+'/actions/artifacts/'+str(ARTIFACT_ID)+'/zip'],check=True,capture_output=True)
archive=root/'verified.zip';archive.write_bytes(p.stdout);assert sha(archive)==ARTIFACT_SHA
expected={'DirtTown-Nur-Bulldozer-1.4.2-Setup.exe','DirtTown-Nur-Bulldozer-1.4.2-Source.zip','installer-tests.txt','ui-tests.txt','Installer-Uebersicht.png','Alle-Aenderungen.txt','ModManifest.json','Aenderungen.json','native-resources.json','validation.json','SHA256SUMS.txt'}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==11 and set(z.namelist())==expected;z.extractall(root)
installer=root/'DirtTown-Nur-Bulldozer-1.4.2-Setup.exe';assert sha(installer)==INSTALLER_SHA
v=json.loads((root/'validation.json').read_text())
assert v['version']=='1.4.2' and v['installer_sha256']==INSTALLER_SHA and v['installer_tests']==v['ui_tests']=='PASS'
assert v['payload_files']==5 and v['non_dozer_native_resources']==818 and v['dynamite_native'] and v['all_other_vehicles_native'] and v['tracks_and_wheels_unchanged'] and v['mass_and_hydraulics_unchanged'] and v['animation_rig_unchanged'] and v['ui_utf8_text_checked']
spec=json.loads((root/'ModManifest.json').read_text())
assert spec['Id']=='tk-dozer-only' and spec['Version']=='1.4.2' and spec['GameBuild']=='27290801'
names=['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml','machines/dozer_rig.toml']
assert sorted(f['Name'] for f in spec['Files'])==names and spec['ModdedPackSha256']==v['target_sha256']
assert spec['PreviousPackSha256']=='21677fcb201f9910d9745dc646c55968769336fc90cc440fb1262c60fe13805d'
assert v['power_kw']==1050 and v['rimpull_kn']==1620 and v['blade_width_m']==5.6 and v['blade_height_m']==2
assert v['model']['scale_xyz']==[.8,.8,.8] and v['model']['non_blade_nodes_and_vertices_identical'] and v['model']['normals_topology_materials_paint_identical']
assert abs(v['model']['cutting_edge_z_before']-v['model']['cutting_edge_z_after'])<4e-6
native=json.loads((root/'native-resources.json').read_text());assert len(native)==818 and not set(names)&{r['name'] for r in native}
assert 'rock.toml' in {r['name'] for r in native}
tests=(root/'installer-tests.txt').read_text(encoding='utf-8-sig')
assert 'ALL TESTS PASSED' in tests and 'Dozer-only 1.4.1 -> dozer-only 1.4.2' in tests and 'FAIL:' not in tests
details=json.loads((root/'Aenderungen.json').read_text())
assert details['FullText']==(root/'Alle-Aenderungen.txt').read_text(encoding='utf-8-sig') and 'ALLE ANDEREN SPIELDATEN BLEIBEN ORIGINAL' in details['Overview']
source=zipfile.ZipFile(root/'DirtTown-Nur-Bulldozer-1.4.2-Source.zip')
s=source.read('Setup.cs').decode()
assert 'AssemblyVersion("1.4.2.0")' in s and 'result.Files.Length != 5' in s and '"Übersicht"' in s and 'Änderungen ansehen' in s
assert 'technicalFilter.Text="drive.power"' in s
work=Path(os.environ['GITHUB_WORKSPACE']);notes=(work/'development/Release-Notes-1.4.2.md').read_text()
(root/'Release-Notes.md').write_text(notes)
assets=[root/n for n in sorted(expected-{'SHA256SUMS.txt'})]+[root/'Release-Notes.md']
(root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in assets));assets.append(root/'SHA256SUMS.txt')
assert api('git/ref/heads/main')['object']['sha']==MAIN,'Concurrent main edit; stop'
buildnotes="# Build notes — Bulldozer only 1.4.2\n\nTargets Steam Build 27290801. Only five dozer payload files are active; all other 818 archive resources match native data.\n\nThe new pipeline src/Build-Dozer-Only-142.py starts from the verified 1.4.1 payload. It scales only the three blade working-geometry nodes and their vertices by 0.8 around the previous lower cutting-edge plane. It updates the matching collision hulls, working profile, recovery points, thickness and coarse-mesh reference, and sets drive.power to 1050000 W. Non-blade model nodes and vertices, all normals, topology/material/paint data, track/rad parameters, masses, hydraulics, maximum pull and the animation rig remain unchanged.\n\nFor an installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.2 EXE into src/resources using Assembly.GetManifestResourceStream without running the entry point, then run src/Build-Setup.ps1. The source ZIP contains the generated C# source and detail data; byte-identical recompilation is not claimed.\n\nThe protected generation pipeline expects the development checkout and private native fixture under RUNNER_TEMP/Dozer142. It uses archive.py, asset_helpers.py, generators/excavator.py for mesh-layout/quaternion utilities, and the historical Build-Dozer-140.py for TOML comparison. Those sources remain in this repository; their standalone historical commands are not active end-user mods. Original game archives/executables and private saves are not distributed.\n\nInstallation reconstructs the verified native base before applying the dozer payload. The current manifest is tk-dozer-only with an explicit five-file allow-list and known-build checks. Exact original restoration is retained.\n\nGeometry/configuration checks, all 818 native resources, actual 1.4.1-to-1.4.2 upgrade, install/repeat/restore, guards and UI checks passed on isolated copies. In-game handling, soil/ruts and multiplayer remain untested.\n\nTarget archive SHA-256: 7bdbbe1a3911413926eb93e2a3caf0bfe6b6fbe626b940e2b80c249a581a2f65.\n"
files={'README.md':(work/'development/README-1.4.2.md').read_text(),'CHANGELOG.md':'# Changelog\n\n## 1.4.2 — Smaller blade and 1050 kW\n\n'+notes+'\n\n'+(work/'CHANGELOG.md').read_text().removeprefix('# Changelog').lstrip(),'src/Setup.cs':s,'src/InstallerTests.cs':source.read('InstallerTests.cs').decode(),'src/Build-Setup.ps1':source.read('Build-Setup.ps1').decode(),'src/Build-Dozer-Only-142.py':source.read('Build-Dozer-Only-142.py').decode(),'src/resources/ModManifest.json':(root/'ModManifest.json').read_text(),'src/resources/Aenderungen.json':(root/'Aenderungen.json').read_text(),'src/resources/LIESMICH.txt':details['FullText'],'src/BUILD.md':buildnotes}
for n in ['Release-Notes.md','validation.json','installer-tests.txt','ui-tests.txt','ModManifest.json','SHA256SUMS.txt','native-resources.json']:files['releases/v1.4.2/'+n]=(root/n).read_text(encoding='utf-8-sig')
files['releases/v1.4.2/build-receipt.json']=json.dumps({'build_run':RUN,'artifact_id':ARTIFACT_ID,'artifact_sha256':ARTIFACT_SHA,'installer_sha256':INSTALLER_SHA,'version':'1.4.2','scope':'bulldozer only','payload_files':5,'non_dozer_resources_native':818,'previous_dozer_only_upgrade_tested':True,'power_kw':1050,'blade_width_m':5.6,'blade_height_m':2,'live_gameplay_tested':False},indent=2)+'\n'
tree=api('git/trees','POST',{'base_tree':api('git/commits/'+MAIN)['tree']['sha'],'tree':[{'path':p,'mode':'100644','type':'blob','content':v} for p,v in files.items()]})
commit=api('git/commits','POST',{'message':'Ship bulldozer-only 1.4.2 and restore all other vehicle and dynamite data to stock','tree':tree['sha'],'parents':[MAIN]})
api('git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
subprocess.run(['gh','release','create','v1.4.2','--repo',REPO,'--target',commit['sha'],'--title','Dirt Town Bulldozer Only 1.4.2 — Smaller Blade / 1050 kW','--notes-file',str(root/'Release-Notes.md'),'--draft','--prerelease','--latest=false'],check=True)
subprocess.run(['gh','release','upload','v1.4.2','--repo',REPO]+[str(p) for p in assets],check=True)
subprocess.run(['gh','release','edit','v1.4.2','--repo',REPO,'--draft=false','--prerelease','--latest=false'],check=True)
release=api('releases/tags/v1.4.2');asset=next(a for a in release['assets'] if a['name']==installer.name)
assert len(release['assets'])==12 and not release['draft'] and asset['digest']=='sha256:'+INSTALLER_SHA and asset['size']==installer.stat().st_size
assert api('git/ref/tags/v1.4.2')['object']['sha']==commit['sha']
with urllib.request.urlopen(asset['browser_download_url'],timeout=60) as response:assert hashlib.sha256(response.read()).hexdigest()==INSTALLER_SHA
print('PUBLIC_EXE_DOWNLOAD_VERIFIED')
print(json.dumps({'release':release['html_url'],'installer':asset['browser_download_url'],'commit':commit['sha'],'sha256':INSTALLER_SHA},indent=2))
