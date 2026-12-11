import json, os, sys, subprocess, hashlib, zipfile, struct, base64, time
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'DirtTownUpdate'
sys.path.insert(0,str(Path(os.environ['GITHUB_WORKSPACE'])/'src'))
from archive import Archive
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bundle=json.loads((ROOT/'input.json').read_text(encoding='utf-8-sig'))
for name,expected in bundle['helper_hashes'].items():
 assert name in ('library_file_transfer.py','library_hosted_apps.py')
 assert sha(ROOT/name)==expected
for i,t in enumerate(bundle['transfers']):
 dst=ROOT/('input.rar' if i==0 else 'previous.exe')
 p=subprocess.run([sys.executable,str(ROOT/'library_file_transfer.py'),'materialize',str(dst)],input=json.dumps(t),capture_output=True,text=True)
 if p.returncode:raise SystemExit('Authorized transfer failed; stop without retry: '+str(i))
 assert dst.stat().st_size==t['size_bytes']
seven=Path(r'C:\Program Files\7-Zip\7z.exe')
listing=subprocess.run([str(seven),'l','-slt','-ba',str(ROOT/'input.rar')],check=True,capture_output=True,text=True).stdout
records=[dict(line.split(' = ',1) for line in block.splitlines() if ' = ' in line) for block in listing.split('\n\n')]
selected=[]
for row in records:
 name=row.get('Path','');parts=name.replace('\\','/').split('/')
 if parts[-1].lower() in ('data.pack','dirttown.exe'):
  assert not name.startswith(('/','\\')) and ':' not in name and '..' not in parts
  selected.append(name)
assert len(selected)==2
dest=ROOT/'game';dest.mkdir(exist_ok=True)
subprocess.run([str(seven),'x','-y',str(ROOT/'input.rar'),'-o'+str(dest)]+selected,check=True,capture_output=True)
pack=next(dest.rglob('data.pack'));exe=next(dest.rglob('dirttown.exe'))
assert exe.read_bytes().count(KEY)==1,'Archive key changed; review required'
arc=Archive(pack,KEY)
previous=ROOT/'previous';previous.mkdir(exist_ok=True)
ps=r"""
$a=[Reflection.Assembly]::LoadFile($args[0])
foreach($n in $a.GetManifestResourceNames()) {
 if($n -in @('Payload.zip','Sources.zip','ModManifest.json')) {
 $s=$a.GetManifestResourceStream($n)
 $d=[IO.File]::Create((Join-Path $args[1] $n)); $s.CopyTo($d);$d.Dispose();$s.Dispose()
 }
}
"""
pspath=ROOT/'extract.ps1';pspath.write_text(ps)
subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(pspath),str(ROOT/'previous.exe'),str(previous)],check=True,capture_output=True)
spec=json.loads((previous/'ModManifest.json').read_text(encoding='utf-8-sig'))
payload=zipfile.ZipFile(previous/'Payload.zip');sources=zipfile.ZipFile(previous/'Sources.zip')
out={'pack_sha256':sha(pack),'exe_sha256':sha(exe),'pack_size':pack.stat().st_size,'resources':len(arc.entries),'previous_manifest':spec,'archive_names':list(arc.entries),'source_files':sources.namelist(),'configs':{},'models':{}}
for f in spec['Files']:
 n=f['Name']
 if n not in arc.entries:out.setdefault('removed',[]).append(n);continue
 if n.endswith('.toml'):out['configs'][n]={'native':arc.read(n).decode(),'previous':payload.read(n).decode()}
 elif n.endswith('.mesh'):
  a=arc.read(n);b=payload.read(n)
  out['models'][n]={'native_header':list(struct.unpack_from('<5I',a,4)),'previous_header':list(struct.unpack_from('<5I',b,4)),'same_bytes':a==b}
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
api('contents/development/analysis-27290801.json','PUT',{'message':'Record reviewed vehicle update configuration analysis','branch':'codex/vehicle-update-27290801','content':base64.b64encode(json.dumps(out).encode()).decode()})
print(json.dumps({k:out[k] for k in ('pack_sha256','exe_sha256','pack_size','resources','source_files','models')},indent=2))
# Build only the task-specific source checked into this update branch after review.
deadline=time.time()+3600
while time.time()<deadline:
 p=subprocess.run(['gh','api','repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/Build-27290801.py?ref=codex%2Fvehicle-update-27290801'],capture_output=True,text=True)
 if p.returncode==0:
  item=json.loads(p.stdout);code=base64.b64decode(item['content'])
  (ROOT/'Build-27290801.py').write_bytes(code)
  print('BUILD_SOURCE_BLOB='+item['sha'])
  subprocess.run([sys.executable,'-u',str(ROOT/'Build-27290801.py')],cwd=ROOT,check=True)
  break
 time.sleep(10)
else:raise SystemExit('Reviewed build source not supplied in time')
