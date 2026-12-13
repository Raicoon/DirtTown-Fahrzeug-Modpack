"""Build the requested bulldozer-only package and reset every other archive resource to native."""
import os,sys,json,zipfile,hashlib,subprocess,base64,urllib.request,re,copy,struct,math
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'Dozer142';WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from asset_helpers import build_pack,build_coarse,dump_toml,fnv
from generators import excavator as ex
from importlib.util import spec_from_file_location,module_from_spec
m=spec_from_file_location('previousbuilder',WORK/'src/Build-Dozer-140.py');old=module_from_spec(m);m.loader.exec_module(old)
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
VANILLA='5e8abf264947f3e25e741cf5937c1a087e21cb69e4c560aa150173dbacf9fe28'
GAME_EXE='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
PREVIOUS='21677fcb201f9910d9745dc646c55968769336fc90cc440fb1262c60fe13805d'
NAMES=['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml','machines/dozer_rig.toml']
REPO='Raicoon/DirtTown-Fahrzeug-Modpack';BRANCH='codex/dozer-only-142'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def native_sha(b):return hashlib.sha256(b).hexdigest()
def shrink_blade(b):
 nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=ex.layout(b)
 names={'d5_blade_geo','ext_blade_end_left','ext_blade_end_right'}
 selected={i for i,n in enumerate(nodes) if n[0] in names};assert len(selected)==3
 parent=nodes[next(i for i,n in enumerate(nodes) if n[0]=='d5_blade_geo')][1]
 assert all(nodes[n][1]==parent for n in selected)
 owners={};working=set()
 for node,mat,first,count,base in parts:
  for index in struct.unpack_from('<'+str(count)+'I',b,io+first*4):
   v=base+index
   if v in owners:assert owners[v]==node
   owners[v]=node
   if node in selected:working.add(v)
 def wp(v,blob=b,poses=world):
  n=owners[v];return ex.add(poses[n],ex.rotate(rots[n],struct.unpack_from('<3f',blob,vo+28*v)))
 points=[wp(v) for v in working];floor=min(p[2] for p in points)
 anchor=(world[parent][0],0.0,floor);result=bytearray(b);desired=list(world)
 for n in selected:
  desired[n]=ex.around(world[n],anchor,.8)
  t=ex.inv(rots[parent],ex.sub(desired[n],world[parent]))
  struct.pack_into('<3f',result,24+64*n+36,*t)
 for v in working:
  n=owners[v];dest=ex.around(wp(v),anchor,.8)
  p=ex.inv(rots[n],ex.sub(dest,desired[n]))
  struct.pack_into('<3f',result,vo+28*v,*p)
 out=bytes(result);layout=ex.layout(out);newpoints=[wp(v,out,layout[8]) for v in working]
 assert b[:24]==out[:24] and b[po:vo]==out[po:vo] and b[io:]==out[io:]
 for i in range(nn):
  o=24+64*i
  if i not in selected:assert b[o:o+64]==out[o:o+64]
 for v in range(nv):
  o=vo+28*v
  assert b[o+12:o+28]==out[o+12:o+28] # Uniform scale retains normals and colour.
  if v not in working:assert b[o:o+28]==out[o:o+28]
 bounds=lambda p:[[min(x[k] for x in p),max(x[k] for x in p)] for k in range(3)]
 a,c=bounds(points),bounds(newpoints)
 for i in range(3):assert math.isclose((c[i][1]-c[i][0])/(a[i][1]-a[i][0]),.8,rel_tol=1e-5)
 assert abs(c[1][1]-c[1][0]-5.6)<4e-6 and abs(c[2][0]-floor)<4e-6
 return out,floor-world[parent][2],{'blade_width_before_m':a[1][1]-a[1][0],'blade_width_after_m':c[1][1]-c[1][0],'scale_xyz':[.8,.8,.8],'cutting_edge_z_before':floor,'cutting_edge_z_after':c[2][0],'non_blade_nodes_and_vertices_identical':True,'normals_topology_materials_paint_identical':True,'parts':np,'vertices':nv}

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
 urllib.request.urlretrieve('https://github.com/'+REPO+'/releases/download/v1.4.1/DirtTown-Nur-Bulldozer-1.4.1-Setup.exe',previous)
 assert sha(previous)=='764f19be28bc15392110e7484b85ad7023a2492361981717868922d2717a5fa6'
 resources=ROOT/'resources';resources.mkdir(exist_ok=True)
 ps=ROOT/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);foreach($n in @('Payload.zip','ModManifest.json','Aenderungen.json')){$s=$a.GetManifestResourceStream($n);$o=[IO.File]::Create((Join-Path $args[1] $n));$s.CopyTo($o);$o.Dispose();$s.Dispose()}""",encoding='utf-8')
 subprocess.run(['powershell','-NoProfile','-File',str(ps),str(previous),str(resources)],check=True,capture_output=True)
 z=zipfile.ZipFile(resources/'Payload.zip');full_payload={n:z.read(n) for n in z.namelist()};z.close()
 assert len(full_payload)==5
 payload={n:full_payload[n] for n in NAMES}
 arc=Archive(pack,KEY);previous_pack=ROOT/'previous.pack';build_pack(arc,full_payload,previous_pack);assert sha(previous_pack)==PREVIOUS
 prior=dict(payload);before=old.decode(payload['machines/dozer.toml'])
 assert before['drive']['power']==810000 and before['blade']['width']==7 and before['blade']['height']==2.5
 mesh,anchor,model=shrink_blade(payload['machines/dozer.mesh'])
 c=copy.deepcopy(before);c['drive']['power']=1050000
 c['blade']['width']=5.6;c['blade']['height']=2.0;c['blade']['thickness']*=.8
 c['blade']['profile']=[[anchor+(y-anchor)*.8,z*.8] for y,z in c['blade']['profile']]
 for eye in c.get('recovery',[]):
  if eye.get('unit')==2:eye['at']=[eye['at'][0]*.8,anchor+(eye['at'][1]-anchor)*.8,eye['at'][2]*.8]
 walk=old.decode(payload['machines/dozer.walk.toml']);walk['mesh_hash']=f'{fnv(mesh):016x}'
 for row in walk['hull']:
  if row['body']==2 and (row['part']=='d#_blade_geo' or row['part'].startswith('ext_blade_end_')):
   row['points']=[anchor+(v-anchor)*.8 if i%3==1 else v*.8 for i,v in enumerate(row['points'])]
 payload.update({'machines/dozer.mesh':mesh,'machines/dozer.toml':dump_toml(c),'machines/dozer.walk.toml':dump_toml(walk),'machines/dozer.coarse':build_coarse(payload['machines/dozer.coarse'],fnv(prior['machines/dozer.mesh']),fnv(mesh),model['parts'],model['vertices'])})
 changed=sorted(n for n in payload if payload[n]!=prior[n])
 assert changed==['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml']
 assert c['tracks']==before['tracks'] and c['wheels']==before['wheels'] and c['body']==before['body'] and c['arm']==before['arm'] and c['soil']==before['soil']
 assert c['drive']==dict(before['drive'],power=1050000) and c['blade']['mass']==before['blade']['mass']
 assert payload['machines/dozer_rig.toml']==prior['machines/dozer_rig.toml']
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
 assert c['drive']['power']==1050000 and c['drive']['rimpull']==1620000 and c['blade']['width']==5.6 and c['blade']['height']==2
 spec=json.loads((resources/'ModManifest.json').read_text(encoding='utf-8-sig'))
 spec.update(Id='tk-dozer-only',Version='1.4.2',PreviousPackSha256=PREVIOUS,LegacyPackSha256='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d',AcceptedPackSha256=[VANILLA,PREVIOUS,'f60694e46f83401f4a431f94c9dbf0a0d2a85f4e32aa76c9c8ba7d0bd96c3369','7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d','b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446'],ModdedPackSha256=sha(target),Components=[{'package':'DirtTown-Nur-Bulldozer','version':'1.4.2','files':5}],Files=[{'Name':n,'Size':len(b),'Sha256':native_sha(b)} for n,b in sorted(payload.items())])
 (resources/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
 with zipfile.ZipFile(resources/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):z.writestr(n,b)
 doc=json.loads((resources/'Aenderungen.json').read_text(encoding='utf-8-sig'))
 for section in doc['Sections'][2:]:
  if section['Title']=='Kompatibilität & Bedienung':
   section['Intro']='Nur Bulldozer 1.4.2. Alle anderen Archivdaten entsprechen dem Original dieses Steam-Builds.'
   for row in section['Rows']:
    if row['Setting']=='Multiplayer':row['Note']='Beide Spieler benötigen dieselbe Nur-Bulldozer-Version 1.4.2.'
 for row in doc['Sections'][1]['Rows']:
  changes={'Schildbreite':('5,6 m','Gegenüber 1.4.1: 7,00 → 5,60 m (-20 %). Modell, Kollisionshüllen und Arbeitsbreite angepasst.'),'Schildhöhe':('2 m','Gegenüber 1.4.1: 2,50 → 2,00 m (-20 %). Unterste Modell-Schneidkante bleibt auf derselben Höhe.'),'Schildstärke':('0,0864 m','Schild-Arbeitsgeometrie in allen drei Abmessungen mit Faktor 0,8 verkleinert; Anlenkung bleibt unverändert.'),'Motorleistung':('1050 kW','Gegenüber 1.4.1: 810 → 1050 kW (+240 kW / +29,63 %). Maximale Zugkraft bleibt 1620 kN.')}
  if row['Setting'] in changes:row['After'],row['Note']=changes[row['Setting']]
 doc['Sections'][1]['Intro']='NUR DER BULLDOZER IST MODIFIZIERT: 1050 kW, 1620 kN, Schild 5,60 × 2,00 m. Breitere Ketten und übrige Bulldozer-Einstellungen aus 1.4.1 bleiben erhalten.'
 doc['Sections'][0]['Rows']=[r for s in doc['Sections'][1:] for r in s['Rows']]
 doc['Overview']='''NUR BULLDOZER – VERSION 1.4.2
Für Dirt Town Steam-Build 27290801.

NEU GEGENÜBER 1.4.1:
• Motorleistung von 810 auf 1050 kW angehoben.
• Schild in Breite, Höhe und Tiefe um 20 % verkleinert.
• Neue Arbeitsbreite 5,60 m; konfigurierte Höhe 2,00 m.
• Unterste Modell-Schneidkante bleibt auf derselben Höhe.
• Die breiteren Ketten, die maximale Zugkraft von 1620 kN und die übrigen Bulldozer-Einstellungen bleiben erhalten.

ALLE ANDEREN SPIELDATEN BLEIBEN ORIGINAL:
Muldenkipper, großer Radlader, Bagger, alle anderen Anbaugeräte und Dynamit sind Standard für diesen Steam-Build. Nur fünf Bulldozer-Dateien werden eingebaut.

Persönliche Tastenbelegung und Spielstände bleiben erhalten. Keine automatische Geradeaushilfe.
Original wiederherstellen setzt auch den Bulldozer auf die originale Steam-Version zurück.

Die Wirkung auf Schubleistung, Einsinken und Fahrverhalten muss im Spiel geprüft werden.
'''
 doc['History']='VERSIONSVERLAUF\n\n1.4.2 – Kleineres Schild und 1050 kW\nSchild-Arbeitsgeometrie gegenüber 1.4.1 einheitlich mit Faktor 0,8 verkleinert: Arbeitsbreite 5,60 m, konfigurierte Höhe 2,00 m. Schneidkantenhöhe im Modell erhalten. Motorleistung 1050 kW; Ketten, Masse, maximale Zugkraft und übrige Einstellungen unverändert. Alle anderen Fahrzeuge und Dynamit bleiben Standard.\n\n'+doc['History'].removeprefix('VERSIONSVERLAUF').lstrip()
 doc['Technical']=old.technical_diff(arc,payload)
 doc['Checks']='PRÜFUNGEN 1.4.2\n\nSchild-Geometrie in allen drei Abmessungen mit Faktor 0,8 geprüft. Modellbreite 5,60 m und gleiche unterste Schneidkantenhöhe bestätigt. Alle anderen Modellknoten und Vertices, Normalen, Topologie und Material-/Lackbezüge unverändert. Schild-Kollisionshüllen, Profil, Bergungspunkte und LOD-Referenz gemeinsam angepasst.\n1050 kW Motorleistung; Ketten-/Radparameter, maximale Zugkraft, Masse, Hydraulik, Bodenwerte und Animationsrig unverändert.\nAlle anderen 818 Ressourcen gegen die echte native Basis geprüft; Originalzustand einschließlich Fahrzeuge und Dynamit bestätigt.\nInstallation, echte Aktualisierung von Nur Bulldozer 1.4.1, Wiederholung, exakte Original-Wiederherstellung und Schutzprüfungen auf isolierten Kopien geprüft.\nUI-Suche, Detaildaten und TXT-Inhalt geprüft.\n\nNicht im Spiel geprüft: Einsinken, Spurtiefe, tatsächliche Schubleistung und Zwei-PC-Mehrspieler.\n\nAKTIVE MOD-DATEIEN\n'+'\n'.join(NAMES)+'\n\nZielarchiv SHA-256:\n'+spec['ModdedPackSha256']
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
 setup=setup.replace('1.4.1','1.4.2').replace('bekannte Fahrzeugpakete bis 1.4.0','bekannte Fahrzeugpakete bis 1.4.1')
 tests=(WORK/'src/InstallerTests.cs').read_text(encoding='utf-8-sig').replace('Complete pack 1.4.0 -> dozer-only 1.4.1','Dozer-only 1.4.1 -> dozer-only 1.4.2').replace('Full-pack conversion failed','Previous dozer-pack upgrade failed')
 psbuild=(WORK/'src/Build-Setup.ps1').read_text(encoding='utf-8-sig').replace('DirtTown-Nur-Bulldozer-1.4.1-Setup.exe','DirtTown-Nur-Bulldozer-1.4.2-Setup.exe')
 source=ROOT/'source';source.mkdir(exist_ok=True)
 files={'Setup.cs':setup.encode(),'InstallerTests.cs':tests.encode(),'Build-Setup.ps1':psbuild.encode(),'app.manifest':(WORK/'src/app.manifest').read_bytes(),'Aenderungen.json':(resources/'Aenderungen.json').read_bytes(),'LIESMICH.txt':full.encode(),'Build-Dozer-Only-142.py':Path(__file__).read_bytes()}
 for n,b in files.items():(source/n).write_bytes(b)
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr('Quellcode/'+n,b)
 dist=ROOT/'dist';dist.mkdir(exist_ok=True);installer=dist/'DirtTown-Nur-Bulldozer-1.4.2-Setup.exe'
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
 with zipfile.ZipFile(dist/'DirtTown-Nur-Bulldozer-1.4.2-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
 result={'version':'1.4.2','scope':'bulldozer only; all other archive resources native','game_build':'27290801','installer_sha256':sha(installer),'installer_size':installer.stat().st_size,'target_sha256':spec['ModdedPackSha256'],'previous_pack_sha256':PREVIOUS,'payload_names':NAMES,'payload_files':5,'changed_vs_1_4_1':changed,'non_dozer_native_resources':818,'dynamite_native':True,'all_other_vehicles_native':True,'power_kw':1050,'rimpull_kn':1620,'blade_width_m':5.6,'blade_height_m':2,'blade_thickness_m':c['blade']['thickness'],'tracks_and_wheels_unchanged':True,'mass_and_hydraulics_unchanged':True,'animation_rig_unchanged':True,'model':model,'installer_tests':'PASS','ui_tests':'PASS','ui_utf8_text_checked':True,'live_gameplay_tested':False}
 (dist/'native-resources.json').write_text(json.dumps(preserved,indent=2)+'\n',encoding='utf-8')
 (dist/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 (dist/'SHA256SUMS.txt').write_text(result['installer_sha256']+'  '+installer.name+'\n')
 path='contents/development/dozer-142-build-result.json'
 body={'message':'Record dozer-only and native-resource restoration checks','branch':BRANCH,'content':base64.b64encode(json.dumps(result).encode()).decode()}
 old.api(path,'PUT',body);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
