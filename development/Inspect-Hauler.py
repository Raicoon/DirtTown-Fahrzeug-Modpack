import json,struct,zipfile,subprocess,base64,os,math
from pathlib import Path
root=Path(os.environ['RUNNER_TEMP'])/'hauler';root.mkdir(exist_ok=True)
exe=root/'prior.exe'
import urllib.request,hashlib
urllib.request.urlretrieve('https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.0/DirtTown-Komplettpaket-1.3.0-Setup.exe',exe)
assert hashlib.sha256(exe.read_bytes()).hexdigest()=='7685d20dca9a70450990953518a01abf262effee2d75fd6d22d0d5edff3f3260'
ps=root/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);$s=$a.GetManifestResourceStream('Payload.zip');$d=[IO.File]::Create($args[1]);$s.CopyTo($d);$d.Dispose();$s.Dispose()""")
subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ps),str(exe),str(root/'Payload.zip')],check=True)
z=zipfile.ZipFile(root/'Payload.zip');b=z.read('machines/hauler.mesh')
v,nn,np,nv,ni=struct.unpack_from('<5I',b,4);po=24+64*nn;vo=po+20*np;io=vo+28*nv
nodes=[]
for i in range(nn):
 p=24+64*i;name=b[p:p+32].split(b'\0')[0].decode();parent,*tq=struct.unpack_from('<i7f',b,p+32)
 nodes.append({'name':name,'parent':parent,'t':tq[:3],'q':tq[3:]})
stats={}
for name in ['bed','tailgate','tip_barrel_l','tip_rod_l','front','rear','chain_link']:
 ids=[i for i,n in enumerate(nodes) if n['name']==name]
 if not ids:continue
 node=ids[0];points=[]
 for j in range(np):
  owner,mat,first,count,base=struct.unpack_from('<5I',b,po+20*j)
  if owner!=node:continue
  for k in set(struct.unpack_from('<'+str(count)+'I',b,io+first*4)):
   points.append(struct.unpack_from('<6f',b,vo+28*(base+k)))
 stats[name]={'node':nodes[node],'bounds':[[min(p[k] for p in points),max(p[k] for p in points)] for k in range(3)] if points else None,
 'floor_samples':[p for p in points if abs(p[4])>.95][:15]}
out={'nodes':nodes,'stats':stats,'config':z.read('machines/hauler.toml').decode(),'rig':z.read('machines/hauler_rig.toml').decode()}
body={'message':'Inspect hauler bed geometry and collision coordinate alignment','branch':'codex/hauler-unload-fix','content':base64.b64encode(json.dumps(out).encode()).decode()}
subprocess.run(['gh','api','--method','PUT','repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/hauler-inspection.json','--input','-'],input=json.dumps(body),check=True,capture_output=True,text=True)
print(json.dumps(stats,indent=2))
