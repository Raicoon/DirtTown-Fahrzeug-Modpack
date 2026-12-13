"""Build the requested bulldozer-only package and reset every other archive resource to native."""
import os,sys,json,zipfile,hashlib,subprocess,base64,urllib.request,re
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'OnlyDozer141';WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from asset_helpers import build_pack
from importlib.util import spec_from_file_location,module_from_spec
m=spec_from_file_location('previousbuilder',WORK/'src/Build-Dozer-140.py');old=module_from_spec(m);m.loader.exec_module(old)
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
VANILLA='5e8abf264947f3e25e741cf5937c1a087e21cb69e4c560aa150173dbacf9fe28'
GAME_EXE='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
FULL='f60694e46f83401f4a431f94c9dbf0a0d2a85f4e32aa76c9c8ba7d0bd96c3369'
NAMES=['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml','machines/dozer_rig.toml']
REPO='Raicoon/DirtTown-Fahrzeug-Modpack';BRANCH='codex/dozer-only-141'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def native_sha(b):return hashlib.sha256(b).hexdigest()
def main():
 bundle=json.loads((ROOT/'input.json').read_text(encoding='utf-8-sig'))
 rar=ROOT/'original.rar'
 p=subprocess.run([sys.executable,str(ROOT/'library_file_transfer.py'),'materialize',str(rar)],input=json.dumps(bundle['transfer']),capture_output=True,text=True)
 if p.returncode:raise RuntimeError('Authorized transfer failed; stop without retry')
 assert rar.stat().st_size==297953141
 seven=r'C:\Program Files\7-Zip\7z.exe'
 listing=subprocess.run([seven,'l','-slt','-ba',str(rar)],check=True,capture_output=True,text=True).stdout
 records=[dict(l.split(' = ',1) for l in b.splitlines() if ' = ' in l) for b in listing.split('\n\n')]
 names=[]
 for row in records:
  n=row.get('Path','');parts=n.replace('\\','/').split('/')
  if parts[-1].lower() in ('data.pack','dirttown.exe'):
   assert not n.startswith(('/','\\')) and ':' not in n and '..' not in parts;names.append(n)
 assert len(names)==2
 game=ROOT/'game';game.mkdir(exist_ok=True)
 subprocess.run([seven,'x','-y',str(rar),'-o'+str(game)]+names,check=True,capture_output=True)
 pack=next(game.rglob('data.pack'));exe=next(game.rglob('dirttown.exe'))
 assert sha(pack)==VANILLA and sha(exe)==GAME_EXE
 previous=ROOT/'previous.exe'
 urllib.request.urlretrieve('https://github.com/'+REPO+'/releases/download/v1.4.0/DirtTown-Komplettpaket-1.4.0-Setup.exe',previous)
 assert sha(previous)=='8df26a4265468ce5bba16f6354eb139ecfb52994e60e1877bb0369f4bf82b172'
 resources=ROOT/'resources';resources.mkdir(exist_ok=True)
 ps=ROOT/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);foreach($n in @('Payload.zip','ModManifest.json','Aenderungen.json')){$s=$a.GetManifestResourceStream($n);$o=[IO.File]::Create((Join-Path $args[1] $n));$s.CopyTo($o);$o.Dispose();$s.Dispose()}""",encoding='utf-8')
 subprocess.run(['powershell','-NoProfile','-File',str(ps),str(previous),str(resources)],check=True,capture_output=True)
 z=zipfile.ZipFile(resources/'Payload.zip');full_payload={n:z.read(n) for n in z.namelist()};z.close()
 assert len(full_payload)==36
 payload={n:full_payload[n] for n in NAMES}
 arc=Archive(pack,KEY);previous_pack=ROOT/'previous.pack';build_pack(arc,full_payload,previous_pack);assert sha(previous_pack)==FULL
 target=ROOT/'dozer-only.pack';build_pack(arc,payload,target);check=Archive(target,KEY)
 # Check every resource against the actual native build, not just against the former full mod pack.
 preserved=[]
 for n in arc.entries:
  a,b=check.read(n),arc.read(n)
  assert a==(payload[n] if n in payload else b),n
  if n not in payload:preserved.append({'name':n,'sha256':native_sha(b)})
 assert len(preserved)==818 and all(not n.startswith('machines/dozer') for n in (set(arc.entries)-set(payload)) if n in full_payload)
 assert check.read('rock.toml')==arc.read('rock.toml')
 c=old.decode(payload['machines/dozer.toml'])
 assert c['drive']['power']==810000 and c['drive']['rimpull']==1620000 and c['blade']['width']==7 and c['blade']['height']==2.5
 spec=json.loads((resources/'ModManifest.json').read_text(encoding='utf-8-sig'))
 spec.update(Id='tk-dozer-only',Version='1.4.1',PreviousPackSha256=FULL,LegacyPackSha256='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d',AcceptedPackSha256=[VANILLA,FULL,'7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d','b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446'],ModdedPackSha256=sha(target),Components=[{'package':'DirtTown-Nur-Bulldozer','version':'1.4.1','files':5}],Files=[{'Name':n,'Size':len(b),'Sha256':native_sha(b)} for n,b in sorted(payload.items())])
 (resources/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
 with zipfile.ZipFile(resources/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):z.writestr(n,b)
 doc=json.loads((resources/'Aenderungen.json').read_text(encoding='utf-8-sig'))
 for section in doc['Sections'][2:]:
  if section['Title']=='Kompatibilität & Bedienung':
   section['Intro']='Nur Bulldozer 1.4.1. Alle anderen Archivdaten entsprechen dem Original dieses Steam-Builds.'
   for row in section['Rows']:
    if row['Setting']=='Multiplayer':row['Note']='Beide Spieler benötigen dieselbe Nur-Bulldozer-Version 1.4.1.'
   continue
  section['Intro']='STANDARD: Originaldaten von Steam-Build 27290801. Die früheren Paket-Anpassungen sind entfernt.'
  for row in section['Rows']:row['After']=row['Before'];row['Note']='Originalzustand dieses Steam-Builds; frühere Mod-Anpassung entfernt.'
 doc['Sections'][1]['Intro']='NUR DER BULLDOZER IST MODIFIZIERT: 810 kW, 1620 kN, Schild 7,00 × 2,50 m, 30 % breitere Ketten als im früheren Paket bis 1.3.2.'
 doc['Sections'][0]['Rows']=[r for s in doc['Sections'][1:] for r in s['Rows']]
 doc['Overview']='''NUR BULLDOZER – VERSION 1.4.1
Für Dirt Town Steam-Build 27290801.

Nur der Bulldozer wird verändert:
• Motorleistung 810 kW, maximale Zug-/Schubkraft 1620 kN.
• Schild 7,00 m breit und 2,50 m hoch.
• Breitere Ketten bei unveränderter Masse; Wirkung auf Einsinken noch im Spiel prüfen.

ALLE ANDEREN SPIELDATEN BLEIBEN ORIGINAL:
Muldenkipper, großer Radlader, Bagger, sämtliche anderen Schaufeln/Löffel, Felsgreifer und Dynamit sind auf Standard dieses Steam-Builds.

Bei einer vorhandenen Komplettpaket-Installation stellt dieser Installer zunächst die geprüfte Originalbasis her und baut anschließend ausschließlich die fünf Bulldozer-Dateien ein. So verschwinden auch die früheren Fahrzeug- und Dynamit-Upgrades aus dem Spielarchiv.

Persönliche Tastenbelegung und Spielstände bleiben erhalten. Keine automatische Geradeaushilfe.
Original wiederherstellen setzt auch den Bulldozer auf die originale Steam-Version zurück.

Die Detailseiten zeigen beim Bulldozer die Mod-Werte und bei den übrigen Fahrzeugen die identischen Originalwerte.
'''
 doc['History']='VERSIONSVERLAUF\n\n1.4.1 – Nur Bulldozer; alles andere Standard\nNur fünf Bulldozer-Dateien im Payload. Alle übrigen 818 Archivressourcen entsprechen dem Steam-Original, einschließlich aller anderen Fahrzeuge und Dynamit. Konvertiert bekannte Komplettpakete dieses Builds ohne deren andere Upgrades zu behalten.\n\nFRÜHERE PAKETE (HISTORISCH, NICHT DER AKTIVE UMFANG)\n'+doc['History'].removeprefix('VERSIONSVERLAUF').lstrip()
 doc['Technical']=old.technical_diff(arc,payload)
 doc['Checks']='PRÜFUNGEN 1.4.1\n\nFünf Bulldozer-Payload-Dateien byte-identisch zur Bulldozer-Ausführung aus 1.4.0.\nAlle anderen 818 Ressourcen gegen die echte native Basis geprüft; Originalzustand einschließlich Fahrzeuge, Anbaugeräte und rock.toml/Dynamit bestätigt.\nInstallation, echte Konvertierung vom Komplettpaket 1.4.0, Wiederholung, exakte Original-Wiederherstellung und Schutzprüfungen auf isolierten Kopien geprüft.\nUI-Suche, Detaildaten und TXT-Inhalt geprüft.\n\nNicht im Spiel geprüft: Einsinken, Spurtiefe, tatsächliche Schubleistung und Zwei-PC-Mehrspieler.\n\nAKTIVE MOD-DATEIEN\n'+'\n'.join(NAMES)+'\n\nZielarchiv SHA-256:\n'+spec['ModdedPackSha256']
 full=doc['Overview']+'\n'
 for section in doc['Sections'][1:]:
  full+='\n'+section['Title'].upper()+'\n'+section['Intro']+'\n'
  for row in section['Rows']:full+=row['Setting']+'\n  Original: '+row['Before']+'\n  In dieser Version: '+row['After']+'\n  '+row['Note']+'\n'
 full+='\n'+doc['History']+'\n'+doc['Checks'];doc['FullText']=full
 (resources/'Aenderungen.json').write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
 (resources/'LIESMICH.txt').write_text(full,encoding='utf-8')
 # Read source explicitly as UTF-8. Repair the prior release's Windows code-page roundtrip.
 setup=(WORK/'src/Setup.cs').read_text(encoding='utf-8-sig')
 if 'Ã' in setup:
  setup=setup.encode('cp1252').decode('utf-8')
 assert 'Änderungen ansehen' in setup and 'Übersicht' in setup
 setup=setup.replace('1.4.0','1.4.1').replace('"tk-complete-modpack"','"tk-dozer-only"').replace('result.Files.Length != 36','result.Files.Length != 5')
 begin=setup.index('        private static readonly string[] Allowed =');end=setup.index(';',begin)+1
 setup=setup[:begin]+'        private static readonly string[] Allowed = { '+', '.join('"'+n+'"' for n in NAMES)+' };'+setup[end:]
 setup=setup.replace('Dirt Town Komplettpaket','Dirt Town Nur Bulldozer').replace('Dirt Town - Komplettpaket / Installer','Dirt Town - Nur Bulldozer / Installer').replace('DIRT TOWN FAHRZEUG-KOMPLETTPAKET','DIRT TOWN - NUR BULLDOZER')
 setup=setup.replace('Das Fahrzeugpaket 1.4.1 ist bereits installiert.','Das Nur-Bulldozer-Paket 1.4.1 ist bereits installiert.').replace('Komplettes Fahrzeugpaket 1.4.1 installiert. Deine Tastenbelegung bleibt unveraendert.','Nur Bulldozer 1.4.1 installiert. Alle anderen Archivdaten sind original. Deine Tastenbelegung bleibt unveraendert.')
 setup=setup.replace('Fahrzeugpakete 1.3.0 bis 1.3.2 dieses Builds.','bekannte Fahrzeugpakete bis 1.4.0 dieses Builds.').replace('Alles installieren / aktualisieren','Nur Bulldozer installieren')
 setup=setup.replace('technicalFilter.Text="blast.radius"','technicalFilter.Text="drive.power"').replace('Dynamitvergleich nicht auffindbar.','Motorleistungsvergleich nicht auffindbar.')
 setup=re.sub(r'status.Text="Bereit\.[^"]*";','status.Text="Bereit: Nur Bulldozer 1.4.1. Alle anderen Fahrzeugdaten werden auf Original gesetzt.";',setup)
 tests=(WORK/'src/InstallerTests.cs').read_text(encoding='utf-8-sig').replace('1.3.1 / Installer 1.3.2 -> 1.4.0','Complete pack 1.4.0 -> dozer-only 1.4.1').replace('"1.3.1 upgrade failed"','"Full-pack conversion failed"')
 psbuild=(WORK/'src/Build-Setup.ps1').read_text(encoding='utf-8-sig').replace('DirtTown-Komplettpaket-1.4.0-Setup.exe','DirtTown-Nur-Bulldozer-1.4.1-Setup.exe')
 source=ROOT/'source';source.mkdir(exist_ok=True)
 files={'Setup.cs':setup.encode(),'InstallerTests.cs':tests.encode(),'Build-Setup.ps1':psbuild.encode(),'app.manifest':(WORK/'src/app.manifest').read_bytes(),'Aenderungen.json':(resources/'Aenderungen.json').read_bytes(),'LIESMICH.txt':full.encode(),'Build-Dozer-Only-141.py':Path(__file__).read_bytes()}
 for n,b in files.items():(source/n).write_bytes(b)
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr('Quellcode/'+n,b)
 dist=ROOT/'dist';dist.mkdir(exist_ok=True);installer=dist/'DirtTown-Nur-Bulldozer-1.4.1-Setup.exe'
 csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 args=[str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/codepage:65001','/out:'+str(installer),'/win32manifest:'+str(source/'app.manifest')]
 for d in ('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll'):args+=['/reference:'+d]
 for n in ('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt','Aenderungen.json'):args+=['/resource:'+str(resources/n)+','+n]
 args +=[str(source/'Setup.cs'),str(source/'InstallerTests.cs')];subprocess.run(args,check=True)
 fixture=ROOT/'fixture.json';fixture.write_text(json.dumps([{'path':str(pack),'sha256':VANILLA,'previous':str(previous_pack)}]))
 testroot=ROOT/'tests';testroot.mkdir(exist_ok=True)
 subprocess.run([str(installer),'--self-test',str(testroot),str(fixture)],check=True)
 (dist/'installer-tests.txt').write_bytes((testroot/'Setup-Pruefbericht.txt').read_bytes())
 subprocess.run([str(installer),'--ui-check',str(dist/'ui-tests.txt')],check=True)
 subprocess.run([str(installer),'--preview',str(dist/'Installer-Uebersicht.png')],check=True)
 (dist/'Alle-Aenderungen.txt').write_text(full,encoding='utf-8-sig')
 for n in ('ModManifest.json','Aenderungen.json'):(dist/n).write_bytes((resources/n).read_bytes())
 with zipfile.ZipFile(dist/'DirtTown-Nur-Bulldozer-1.4.1-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
 result={'version':'1.4.1','scope':'bulldozer only; all other archive resources native','game_build':'27290801','installer_sha256':sha(installer),'installer_size':installer.stat().st_size,'target_sha256':spec['ModdedPackSha256'],'previous_full_pack_sha256':FULL,'payload_names':NAMES,'payload_files':5,'dozer_payload_identical_to_1_4_0':True,'non_dozer_native_resources':818,'dynamite_native':True,'all_other_vehicles_native':True,'installer_tests':'PASS','ui_tests':'PASS','ui_utf8_text_checked':True,'live_gameplay_tested':False}
 (dist/'native-resources.json').write_text(json.dumps(preserved,indent=2)+'\n',encoding='utf-8')
 (dist/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 (dist/'SHA256SUMS.txt').write_text(result['installer_sha256']+'  '+installer.name+'\n')
 path='contents/development/dozer-only-build-result.json'
 body={'message':'Record dozer-only and native-resource restoration checks','branch':BRANCH,'content':base64.b64encode(json.dumps(result).encode()).decode()}
 old.api(path,'PUT',body);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
