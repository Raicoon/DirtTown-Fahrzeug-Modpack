"""Rebuild the approved vehicle upgrades on the supplied Build 27290801 archive."""
import os,sys,json,copy,math,struct,hashlib,zipfile,base64,subprocess,re,shutil
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'DirtTownUpdate'
WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from asset_helpers import fnv,dump_toml,build_coarse,build_pack
from generators import dozer,hauler,excavator
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
PACK_SHA='5e8abf264947f3e25e741cf5937c1a087e21cb69e4c560aa150173dbacf9fe28'
EXE_SHA='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
VERSION='1.3.0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(b):return __import__('tomllib').loads(b.decode('utf-8-sig'))
def near(a,b,tol=3e-6):return all(abs(x-y)<=tol for x,y in zip(a,b))
def loader_mesh(native,previous):
 nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=excavator.layout(native)
 old=excavator.layout(previous)
 assert (nn,np,nv,ni)==old[:4] and native[po:vo]==previous[po:vo] and native[io:io+ni*4]==previous[io:io+ni*4]
 assert [(n[0],n[1],n[3]) for n in nodes]==[(n[0],n[1],n[3]) for n in old[7]]
 result=bytearray(native);owners={}
 for node,mat,first,count,base in parts:
  for index in struct.unpack_from('<'+str(count)+'I',native,io+first*4):
   v=base+index
   if v in owners:assert owners[v]==node
   owners[v]=node
 frozen=scaled=0
 for v,node in owners.items():
  name=nodes[node][0];o=vo+28*v
  vals=struct.unpack_from('<6fI',native,o);p=vals[:3];n=vals[3:6];color=vals[6]
  if name=='bucket':
   prior=struct.unpack_from('<3f',previous,o)
   if near(prior,p,1e-6):frozen+=1;continue
   desired=tuple(x*1.08 for x in p)
   assert near(prior,desired,1e-6),('Unreviewed loader bucket geometry',v,p,prior)
   struct.pack_into('<3f',result,o,*desired);scaled+=1
  elif name.startswith('wheel_') or name=='rear_axle':
   q=rots[node]
   desired=excavator.inv(q,excavator.mult(excavator.rotate(q,p),(1.1,1,1)))
   normal=excavator.inv(q,excavator.mult(excavator.rotate(q,n),(1/1.1,1,1)))
   length=math.sqrt(sum(x*x for x in normal));assert length>1e-8
   struct.pack_into('<6fI',result,o,*desired,*(x/length for x in normal),color)
 for i,(name,parent,t,q) in enumerate(nodes):
  if name.startswith('wheel_') or name=='rear_axle':
   assert parent<0
   desired=[t[0]*1.1,t[1]+.12,t[2]]
   assert near(desired,old[7][i][2],1e-6)
   struct.pack_into('<3f',result,24+64*i+36,*desired)
 assert scaled>1000 and frozen>100
 return bytes(result),{'nodes':nn,'parts':np,'vertices':nv,'frozen_mount_vertices':frozen,'scaled_bucket_vertices':scaled}
def loader_walk(native,previous,h):
 c=copy.deepcopy(native);c['mesh_hash']=f'{h:016x}'
 if all(row['part']=='bucket' for row in c['hull']):
  assert len(c['hull'])==len(previous['hull'])
  for row,old in zip(c['hull'],previous['hull']):
   assert {k:v for k,v in row.items() if k!='points'}=={k:v for k,v in old.items() if k!='points'}
   assert len(row['points'])==len(old['points'])
   out=[]
   for i in range(0,len(row['points']),3):
    p=row['points'][i:i+3];q=old['points'][i:i+3]
    if near(p,q,1e-10):out.extend(p)
    else:
     scaled=[x*1.08 for x in p];assert near(scaled,q,1e-10),('Loader collision changed',p,q)
     out.extend(scaled)
   row['points']=out
 else:
  for row in c['hull']:
   if row['part'].startswith('wheel_') or row['part']=='rear_axle':
    row['points']=[v*1.1 if i%3==0 else v+.12 if i%3==1 else v for i,v in enumerate(row['points'])]
 return c
def validate_mesh(a,b):
 nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=excavator.layout(a)
 assert len(a)==len(b) and a[:24]==b[:24] and a[po:vo]==b[po:vo] and a[io:]==b[io:]
 for i in range(nn):
  p=24+64*i
  assert a[p:p+36]==b[p:p+36] and a[p+48:p+64]==b[p+48:p+64]
 for v in range(nv):
  p=vo+28*v;assert a[p+24:p+28]==b[p+24:p+28]
  assert all(math.isfinite(x) for x in struct.unpack_from('<6f',b,p))
 return {'nodes':nn,'parts':np,'vertices':nv,'triangles':ni//3}
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def main():
 game=ROOT/'game';pack=next(game.rglob('data.pack'));exe=next(game.rglob('dirttown.exe'))
 assert sha(pack)==PACK_SHA and sha(exe)==EXE_SHA
 assert b'5c25db8fe242' in exe.read_bytes(),'Unexpected embedded game build id'
 arc=Archive(pack,KEY);previous=zipfile.ZipFile(ROOT/'previous'/'Payload.zip')
 oldspec=json.loads((ROOT/'previous'/'ModManifest.json').read_text(encoding='utf-8-sig'))
 replacements={};reports={};configs={}
 def parsed(n):return decode(arc.read(n))
 for model in ['dozer','hauler','large_loader','excavator','planing_bucket','rock_bucket','rock_claw','loader_planing_bucket','loader_rock_bucket']:
  prefix='machines/'+model;native=arc.read(prefix+'.mesh')
  if model=='dozer':mesh,report=dozer.build_mesh(native)
  elif model=='hauler':mesh,report=hauler.build_mesh(native)
  elif model=='large_loader':mesh,report=loader_mesh(native,previous.read(prefix+'.mesh'))
  else:
   if model=='excavator':
    old=excavator.layout(previous.read(prefix+'.mesh'));new=excavator.layout(native)
    assert new[7][new[-1][31][0]][0]=='bucket' and new[-1][31][1]==old[-1][31][1] and new[-1][31][3]==old[-1][31][3]
    np,_=excavator.components(native,new[-1][31],new[5],new[6]);op,_=excavator.components(previous.read(prefix+'.mesh'),old[-1][31],old[5],old[6])
    assert sorted(tuple(round(v,5) for v in p) for p in np.values())==sorted(tuple(round(v,5) for v in p) for p in op.values()),'Excavator mount geometry changed'
   mesh,report,_=excavator.mesh(native,model)
  reports[model]={**validate_mesh(native,mesh),**report}
  h=fnv(mesh);oldh=fnv(native)
  replacements[prefix+'.mesh']=mesh
  replacements[prefix+'.coarse']=build_coarse(arc.read(prefix+'.coarse'),oldh,h,reports[model]['parts'],reports[model]['vertices'])
  c=parsed(prefix+'.toml')
  if model=='dozer':
   c=dozer.build_config(c)
   c['tracks']['lateral_friction']=2.4
   for k in ('pivot_speed','turn_speed','load_sense'):
    if k in decode(previous.read(prefix+'.toml'))['drive']:c['drive'][k]=decode(previous.read(prefix+'.toml'))['drive'][k]
   for lamp in c.get('lamp',[]):lamp['at']=[v*1.08 for v in lamp['at']]
   c['exhaust']['at']=[v*1.08 for v in c['exhaust']['at']]
   replacements['machines/dozer_rig.toml']=dump_toml(dozer.build_rig(parsed('machines/dozer_rig.toml')))
  elif model=='hauler':
   c=hauler.build_config(c)
   for lamp in c.get('lamp',[]):lamp['at'][0]*=1.1
   c['exhaust']['at'][0]*=1.1
   rig=parsed('machines/hauler_rig.toml')
   for beam in rig['beam']:beam['at'][0]*=1.1;beam['at'][1]+=.12
   replacements['machines/hauler_rig.toml']=dump_toml(rig)
  elif model=='large_loader':
   c['body']['mass_rear']*=1.25;c['body']['rear_com_z']=-1.48
   c['wheels']['axle_y']+=.12;c['wheels']['hub_y']+=.12
   for k in ('track','width'):c['wheels'][k]*=1.1
   c['wheels']['tyre_damping']=.85
   for k in ('power','rimpull'):c['drive'][k]*=1.25
   c['drive']['steer_rate']=.7;c['drive']['roll_max_deg']=10
   c['arm']['lift_max_deg']=65.0
   for k in ('lift_force','tilt_force'):c['arm'][k]*=1.4
   c['bucket']=excavator.scale_bucket(c['bucket'],loader=True)
   c['attachments']['bucket_mass']=round(c['attachments']['bucket_mass']*1.08**3)
   for eye in c.get('bucket_eyes',{}).get('recovery',[]):eye['at']=[v*1.08 for v in eye['at']]
  elif model=='excavator':
   c=excavator.excavator_config(c)
   c['arm']['boom_rate']*=.8;c['arm']['rise_s']=.25
  elif model=='rock_claw':c=excavator.claw_config(c)
  else:
   c['bucket']=excavator.scale_bucket(c['bucket'],loader=model.startswith('loader_'))
   if 'attachments' in c:c['attachments']['bucket_mass']=round(c['attachments']['bucket_mass']*1.08**3)
   for eye in c.get('bucket_eyes',{}).get('recovery',[]):eye['at']=[v*1.08 for v in eye['at']]
  configs[model]=c
  replacements[prefix+'.toml']=dump_toml(c)
  suffixes=['.walk.toml']
  if model=='large_loader':suffixes+=['.bucket.walk.toml']
  if model=='excavator':suffixes+=['.excavator_bucket.walk.toml']
  for suffix in suffixes:
   n=prefix+suffix
   if n not in arc.entries:continue
   w=parsed(n);assert w['mesh_hash']==f'{oldh:016x}'
   if model=='dozer':w=dozer.build_walk(w,h)
   elif model=='hauler':w=hauler.build_walk(w,h)
   elif model=='large_loader':w=loader_walk(w,decode(previous.read(n)),h)
   else:w=excavator.walk(w,h,suffix=='.walk.toml')
   replacements[n]=dump_toml(w)
  print('Rebuilt '+model,flush=True)
 rock=parsed('rock.toml')
 for k in ('radius','crater_radius','soil_radius','rock_soil_radius'):rock['blast'][k]*=1.5
 replacements['rock.toml']=dump_toml(rock)
 assert set(replacements)=={f['Name'] for f in oldspec['Files']}|{'machines/hauler_rig.toml'} and len(replacements)==36
 # Native update features and all machine controls remain native.
 for model,c in configs.items():
  n=parsed('machines/'+model+'.toml')
  for key in ('keys','camera','cab','wipers','tell_tale'):
   if key in n and model!='dozer':assert c[key]==n[key],(model,key)
 assert configs['excavator']['tiltrotator']==parsed('machines/excavator.toml')['tiltrotator']
 assert configs['excavator']['coupler']==parsed('machines/excavator.toml')['coupler']
 assert configs['excavator']['arm']['relief_load']==2.0
 assert math.isclose(configs['dozer']['blade']['height'],2.0)
 assert configs['dozer']['blade']['angle_max_deg']==parsed('machines/dozer.toml')['blade']['angle_max_deg']
 assert configs['large_loader']['arm']['lift_max_deg']==65.0
 out=ROOT/'build';out.mkdir(exist_ok=True)
 target=out/'data.pack'
 build_pack(arc,replacements,target)
 check=Archive(target,KEY)
 for n in arc.entries:
  assert check.read(n)==(replacements[n] if n in replacements else arc.read(n)),n
 for model in configs:
  n='machines/'+model+'.mesh';h=fnv(replacements[n])
  for suffix in ('.walk.toml','.bucket.walk.toml','.excavator_bucket.walk.toml'):
   p='machines/'+model+suffix
   if p in replacements:assert decode(replacements[p])['mesh_hash']==f'{h:016x}'
 spec=dict(oldspec)
 spec.update(Version=VERSION,GameBuild='27290801',ExeSha256=EXE_SHA,OriginalPackSha256=PACK_SHA,OriginalPackSize=pack.stat().st_size,OriginalHeaderBase64=base64.b64encode(pack.read_bytes()[:24]).decode(),ModdedPackSha256=sha(target),AcceptedPackSha256=[PACK_SHA],PreviousPackSha256=None,LegacyPackSha256=None,Files=[{'Name':n,'Size':len(replacements[n]),'Sha256':hashlib.sha256(replacements[n]).hexdigest()} for n in sorted(replacements)])
 resources=out/'resources';resources.mkdir(exist_ok=True)
 with zipfile.ZipFile(resources/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(replacements.items()):z.writestr(n,b)
 (resources/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
 setup=(WORK/'src/Setup.cs').read_text().replace('1.2.1','1.3.0').replace('27184849','27290801')
 setup=setup.replace('result.Files.Length != 35','result.Files.Length != 36').replace('"machines/hauler.mesh",','"machines/hauler.mesh", "machines/hauler_rig.toml",')
 setup=setup.replace('Unterstuetzt werden das Original und Version 1.1.0 dieses Builds.','Bitte zuerst das aktuelle Steam-Original dieses Builds herstellen. Alte Archive werden nicht uebernommen.')
 tests=(WORK/'src/InstallerTests.cs').read_text().replace('27184849','27290801')
 start=tests.index('                string previous=Path.GetFullPath(');end=tests.index('                foreach(var binding',start)
 tests=tests[:start]+'''                Assert(!Core.IsAccepted("0646eafd932afa9cebf4f38b8f9bfad05d5a93ff68cb1c0d64356f3f862b1163"),"Old vanilla accepted");
                Assert(!Core.IsAccepted("79441cd3e8f7c22be9b83db0980e79e80f0deb1f78792c0fdfa5c08a1b485521"),"Old mod accepted");
                note("PASS: Previous-build original and mod archives rejected; no old-build downgrade.");
'''+tests[end:]
 source=out/'source';source.mkdir(exist_ok=True)
 (source/'Setup.cs').write_text(setup,encoding='utf-8')
 (source/'InstallerTests.cs').write_text(tests,encoding='utf-8')
 shutil.copyfile(WORK/'src/app.manifest',source/'app.manifest')
 shutil.copyfile(WORK/'src/Build-Setup.ps1',source/'Build-Setup.ps1')
 readme='''Dirt Town Fahrzeug-Komplettpaket 1.3.0
Fuer Steam-Build 27290801 / 0.2.0 5c25db8fe242.
Spiel speichern und vollstaendig beenden. EXE starten, Spielordner pruefen und Alles installieren / aktualisieren anklicken.
Die Originaldatei wird vor dem Einbau gesichert. Original wiederherstellen setzt exakt diesen Steam-Build zurueck.
Alle Spieler benoetigen dasselbe Spiel und dasselbe Fahrzeugpaket.
Enthaelt keine Geradeaushilfe und keine Aenderung der Tastenbelegung.
Radlader-Hubwinkel 65 Grad, groessere Schaufeln, Leistungs- und Stabilitaetswerte sowie Dynamit-Radius +50 Prozent bleiben enthalten.
Bagger nutzt das aktuelle Modell und den neuen absetzbaren Tiltrotator. Native Steuerungsverbesserungen bleiben erhalten.
Automatisch geprueft: Archiv, Modelle, Seiten-Daten, Installation und exakte Wiederherstellung.
Fahren, Beladen, Kippen, Sprengen und Mehrspielerbetrieb wurden fuer diesen Build nicht im Spiel getestet.
'''
 (resources/'LIESMICH.txt').write_text(readme,encoding='utf-8')
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in source.iterdir():z.write(p,'Quellcode/'+p.name)
  z.write(Path(__file__),'Quellcode/Rebase-27290801.py')
  for p in (WORK/'src').rglob('*.py'):z.write(p,'Quellcode/python/'+str(p.relative_to(WORK/'src')).replace('\\','/'))
  z.write(resources/'ModManifest.json','ModManifest.json')
 dist=ROOT/'dist';dist.mkdir(exist_ok=True)
 installer=dist/'DirtTown-Komplettpaket-1.3.0-Setup.exe'
 csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 args=[str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/out:'+str(installer),'/win32manifest:'+str(source/'app.manifest')]
 for dll in ('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll'):args+=['/reference:'+dll]
 for n in ('Payload.zip','ModManifest.json','LIESMICH.txt','Sources.zip'):args+=['/resource:'+str(resources/n)+','+n]
 args += [str(source/'Setup.cs'),str(source/'InstallerTests.cs')]
 subprocess.run(args,check=True)
 fixture=ROOT/'fixture.json';fixture.write_text(json.dumps([{'path':str(pack),'sha256':PACK_SHA}]))
 testdir=ROOT/'installer-tests';testdir.mkdir(exist_ok=True)
 subprocess.run([str(installer),'--self-test',str(testdir),str(fixture)],check=True)
 shutil.copyfile(testdir/'Setup-Pruefbericht.txt',dist/'installer-tests.txt')
 digest=sha(installer)
 (dist/'SHA256SUMS.txt').write_text(digest+'  '+installer.name+'\n')
 report={'version':VERSION,'game_build':'27290801','game_id':'5c25db8fe242','original_sha256':PACK_SHA,'exe_sha256':EXE_SHA,'target_sha256':spec['ModdedPackSha256'],'installer_sha256':digest,'installer_size':installer.stat().st_size,'changed_resources':36,'untouched_resources':len(arc.entries)-36,'total_resources':len(arc.entries),'models':reports,'controls':'native settings preserved; no input file modified','heading_assist':'not included','native_gameplay_test':'not performed','two_pc_multiplayer_test':'not performed','installer_tests':'PASS','new_tiltrotator_and_relief_settings_preserved':True,'new_hauler_rig_beam_positions_matched_to_mod_chassis':True}
 (dist/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
 (dist/'LIESMICH.txt').write_text(readme)
 shutil.copyfile(resources/'ModManifest.json',dist/'ModManifest.json')
 # Source-only package: no original archive, executable, saves or transfer credentials.
 with zipfile.ZipFile(dist/'DirtTown-Komplettpaket-1.3.0-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in source.iterdir():z.write(p,p.name)
  z.write(Path(__file__),'Rebase-27290801.py')
  for p in (WORK/'src').rglob('*.py'):z.write(p,'python/'+str(p.relative_to(WORK/'src')).replace('\\','/'))
  z.write(resources/'ModManifest.json','ModManifest.json')
 return report
