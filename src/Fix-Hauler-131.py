"""Build a width-only hauler-bed correction; retain all other vehicle payload bytes."""
import os,sys,json,zipfile,hashlib,subprocess,struct,math,base64,copy,urllib.request,shutil
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'HaulerFix';WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from asset_helpers import build_pack,build_coarse,dump_toml,fnv
from generators import hauler
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
VANILLA='5e8abf264947f3e25e741cf5937c1a087e21cb69e4c560aa150173dbacf9fe28'
GAME_EXE='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
OLD_PACK='b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def report(obj):
 target='contents/development/hauler-build-result.json'
 api(target,'PUT',{'message':'Record hauler correction and validation','branch':'codex/hauler-unload-fix','content':base64.b64encode(json.dumps(obj).encode()).decode()})
def main():
 bundle=json.loads((ROOT/'input.json').read_text(encoding='utf-8-sig'))
 for h in bundle['helpers']:assert sha(ROOT/h['name'])==bundle['helper_hashes'][h['name']]
 rar=ROOT/'original.rar'
 p=subprocess.run([sys.executable,str(ROOT/'library_file_transfer.py'),'materialize',str(rar)],input=json.dumps(bundle['transfer']),capture_output=True,text=True)
 if p.returncode:raise RuntimeError('Authorized transfer failed; stop without retry')
 assert rar.stat().st_size==bundle['transfer']['size_bytes']
 seven=r'C:\Program Files\7-Zip\7z.exe'
 listing=subprocess.run([seven,'l','-slt','-ba',str(rar)],check=True,capture_output=True,text=True).stdout
 records=[dict(l.split(' = ',1) for l in b.splitlines() if ' = ' in l) for b in listing.split('\n\n')]
 names=[]
 for row in records:
  n=row.get('Path','');parts=n.replace('\\','/').split('/')
  if parts[-1].lower() in ('data.pack','dirttown.exe'):
   assert not n.startswith(('/','\\')) and ':' not in n and '..' not in parts
   names.append(n)
 assert len(names)==2
 game=ROOT/'game';game.mkdir(exist_ok=True)
 subprocess.run([seven,'x','-y',str(rar),'-o'+str(game)]+names,check=True,capture_output=True)
 pack=next(game.rglob('data.pack'));exe=next(game.rglob('dirttown.exe'))
 assert sha(pack)==VANILLA and sha(exe)==GAME_EXE
 previous=ROOT/'previous.exe'
 urllib.request.urlretrieve('https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.0/DirtTown-Komplettpaket-1.3.0-Setup.exe',previous)
 assert sha(previous)=='7685d20dca9a70450990953518a01abf262effee2d75fd6d22d0d5edff3f3260'
 resources=ROOT/'resources';resources.mkdir(exist_ok=True)
 ps=ROOT/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);foreach($n in @('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt')){$s=$a.GetManifestResourceStream($n);$d=[IO.File]::Create((Join-Path $args[1] $n));$s.CopyTo($d);$d.Dispose();$s.Dispose()}""")
 subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ps),str(previous),str(resources)],check=True,capture_output=True)
 prior=zipfile.ZipFile(resources/'Payload.zip')
 payload={n:prior.read(n) for n in prior.namelist()};original_payload=dict(payload)
 spec=json.loads((resources/'ModManifest.json').read_text())
 assert len(payload)==36 and spec['ModdedPackSha256']==OLD_PACK
 arc=Archive(pack,KEY)
 oldfixture=ROOT/'previous.pack';build_pack(arc,payload,oldfixture);assert sha(oldfixture)==OLD_PACK
 native=__import__('tomllib').loads(arc.read('machines/hauler.toml').decode())
 hauler.WIDTH=1.25;hauler.LENGTH=1.0
 config=hauler.build_config(native)
 for lamp in config.get('lamp',[]):lamp['at'][0]*=hauler.TRACK
 config['exhaust']['at'][0]*=hauler.TRACK
 oldmesh=arc.read('machines/hauler.mesh');mesh,model=hauler.build_mesh(oldmesh)
 nh=fnv(mesh)
 walk=__import__('tomllib').loads(arc.read('machines/hauler.walk.toml').decode())
 changed={
 'machines/hauler.toml':dump_toml(config),
 'machines/hauler.mesh':mesh,
 'machines/hauler.coarse':build_coarse(arc.read('machines/hauler.coarse'),fnv(oldmesh),nh,model['parts'],model['vertices']),
 'machines/hauler.walk.toml':dump_toml(hauler.build_walk(walk,nh))}
 # Independent longitudinal-regression checks: no bed/gate length or height is scaled.
 for k in ('front_z','chute_z','lip_z','tip_lever','front_lean_deg','floor_y','knee_y','rail_y','tip_max_deg'):
  assert math.isclose(config['bed'][k],native['bed'][k],abs_tol=1e-12),k
 for k in ('pivot','chain_eye','chain_anchor','foot','bend','top'):
  assert config['tailgate'][k][1:]==native['tailgate'][k][1:],k
 assert math.isclose(config['bed']['floor_half_width']/native['bed']['floor_half_width'],1.25)
 assert math.isclose(config['bed']['rail_half_width']/native['bed']['rail_half_width'],1.25)
 v,nn,np,nv,ni=struct.unpack_from('<5I',oldmesh,4);po=24+64*nn;vo=po+20*np;io=vo+28*nv
 assert oldmesh[:24]==mesh[:24] and oldmesh[po:vo]==mesh[po:vo] and oldmesh[io:]==mesh[io:]
 max_error=0.
 for i in range(nn):
  off=24+64*i
  assert oldmesh[off:off+36]==mesh[off:off+36] and oldmesh[off+48:off+64]==mesh[off+48:off+64]
  a=struct.unpack_from('<3f',oldmesh,off+36);b=struct.unpack_from('<3f',mesh,off+36)
  max_error=max(max_error,abs(a[1]-b[1]),abs(a[2]-b[2]))
 for i in range(nv):
  off=vo+28*i;a=struct.unpack_from('<6f',oldmesh,off);b=struct.unpack_from('<6f',mesh,off)
  assert all(math.isfinite(x) for x in b) and oldmesh[off+24:off+28]==mesh[off+24:off+28]
  max_error=max(max_error,abs(a[1]-b[1]),abs(a[2]-b[2]))
 assert max_error<3e-6,max_error
 newwalk=__import__('tomllib').loads(changed['machines/hauler.walk.toml'].decode())
 for a,b in zip(walk['hull'],newwalk['hull']):
  assert a['part']==b['part'] and a['body']==b['body']
  assert all(x==y for i,(x,y) in enumerate(zip(a['points'],b['points'])) if i%3 in (1,2))
 payload.update(changed)
 assert {n for n in payload if payload[n]!=original_payload[n]}==set(changed)
 target=ROOT/'corrected.pack';build_pack(arc,payload,target)
 check=Archive(target,KEY)
 for n in arc.entries:assert check.read(n)==(payload[n] if n in payload else arc.read(n)),n
 spec.update(Version='1.3.1',ModdedPackSha256=sha(target),PreviousPackSha256=OLD_PACK,AcceptedPackSha256=[VANILLA,OLD_PACK])
 spec['Files']=[{'Name':n,'Size':len(b),'Sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(payload.items())]
 with zipfile.ZipFile(resources/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):z.writestr(n,b)
 (resources/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n')
 setup=(WORK/'src/Setup.cs').read_text().replace('1.3.0','1.3.1')
 setup=setup.replace('Bitte zuerst das aktuelle Steam-Original dieses Builds herstellen. Alte Archive werden nicht uebernommen.','Unterstuetzt werden das aktuelle Steam-Original und Fahrzeugpaket 1.3.0 dieses Builds.')
 tests=(WORK/'src/InstallerTests.cs').read_text()
 marker='                foreach(var binding in bindingSnapshots)'
 upgrade='''                File.Copy(Path.Combine(baseDir,"dirttown.exe"),exe,true);
                File.Copy(sources[0]["previous"],pack,true);
                Assert(Core.Hash(pack)==Core.Spec.PreviousPackSha256,"Previous fixture mismatch");
                Core.Install(game,delegate{},false);
                Assert(Core.Hash(pack)==Core.Spec.ModdedPackSha256,"1.3.0 upgrade failed");
                Core.Restore(game,delegate{});
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Upgrade restore failed");
                note("PASS: Actual 1.3.0 -> 1.3.1 upgrade and exact vanilla restoration.");
'''
 assert marker in tests;tests=tests.replace(marker,upgrade+marker)
 source=ROOT/'source';source.mkdir(exist_ok=True)
 for name,text in {'Setup.cs':setup,'InstallerTests.cs':tests,'Build-Setup.ps1':(WORK/'src/Build-Setup.ps1').read_text().replace('1.3.0','1.3.1'),'hauler.py':(WORK/'src/generators/hauler.py').read_text().replace('WIDTH=1.12','WIDTH=1.25').replace('LENGTH=1.25/WIDTH','LENGTH=1.0')}.items():(source/name).write_text(text)
 shutil.copyfile(WORK/'src/app.manifest',source/'app.manifest')
 readme=(resources/'LIESMICH.txt').read_text().replace('1.3.0','1.3.1')+'\nMuldenkipper-Korrektur: etwa 25 Prozent mehr Muldenvolumen durch Breite. Laenge, Hoehe und Laengspositionen der Heckklappe entsprechen wieder dem Original. Vollstaendige Entleerung im Spiel noch zu pruefen.\n'
 (resources/'LIESMICH.txt').write_text(readme)
 previous_sources=zipfile.ZipFile(resources/'Sources.zip')
 source_dict={n:previous_sources.read(n) for n in previous_sources.namelist()}
 for p in source.iterdir():source_dict['Quellcode/'+p.name]=p.read_bytes()
 source_dict['Quellcode/Fix-Hauler-131.py']=Path(__file__).read_bytes()
 source_dict['ModManifest.json']=(resources/'ModManifest.json').read_bytes()
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(source_dict.items()):z.writestr(n,b)
 dist=ROOT/'dist';dist.mkdir(exist_ok=True);installer=dist/'DirtTown-Komplettpaket-1.3.1-Setup.exe'
 csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 args=[str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/out:'+str(installer),'/win32manifest:'+str(source/'app.manifest')]
 for d in ('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll'):args+=['/reference:'+d]
 for n in ('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt'):args+=['/resource:'+str(resources/n)+','+n]
 args +=[str(source/'Setup.cs'),str(source/'InstallerTests.cs')]
 subprocess.run(args,check=True)
 fixture=ROOT/'fixture.json';fixture.write_text(json.dumps([{'path':str(pack),'previous':str(oldfixture)}]))
 testdir=ROOT/'tests';testdir.mkdir(exist_ok=True)
 subprocess.run([str(installer),'--self-test',str(testdir),str(fixture)],check=True)
 shutil.copyfile(testdir/'Setup-Pruefbericht.txt',dist/'installer-tests.txt')
 digest=sha(installer);(dist/'SHA256SUMS.txt').write_text(digest+'  '+installer.name+'\n')
 shutil.copyfile(resources/'ModManifest.json',dist/'ModManifest.json');shutil.copyfile(resources/'LIESMICH.txt',dist/'LIESMICH.txt')
 with zipfile.ZipFile(dist/'DirtTown-Komplettpaket-1.3.1-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in source.iterdir():z.write(p,p.name)
  z.write(Path(__file__),'Fix-Hauler-131.py')
 result={'version':'1.3.1','game_build':'27290801','installer_sha256':digest,'installer_size':installer.stat().st_size,'target_sha256':spec['ModdedPackSha256'],'previous_pack_sha256':OLD_PACK,'changed_vs_1_3_0':sorted(changed),'other_payload_resources_identical':32,'native_resources_preserved':787,'bed_width_scale':1.25,'bed_length_scale':1.0,'nominal_bed_volume_scale':1.25,'max_model_yz_error_m':max_error,'bed_and_tailgate_longitudinal_configuration':'native','installer_tests':'PASS','actual_unloading_test':'not performed','two_pc_multiplayer_test':'not performed'}
 (dist/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 report({'status':'success','result':result})
if __name__=='__main__':
 try:main()
 except Exception:
  import traceback
  error=traceback.format_exc()
  try:report({'status':'failed','error':error})
  except Exception:pass
  raise
