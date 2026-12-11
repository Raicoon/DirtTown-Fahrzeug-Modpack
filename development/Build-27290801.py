import os,json,subprocess,base64,time,runpy,traceback,sys,zipfile
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'DirtTownUpdate'
WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from generators import excavator
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
arc=Archive(next((ROOT/'game').rglob('data.pack')),KEY)
prev=zipfile.ZipFile(ROOT/'previous'/'Payload.zip')
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def report(obj):
 target='contents/development/build-status-27290801.json'
 body={'message':'Report vehicle model validation','branch':'codex/vehicle-update-27290801','content':base64.b64encode(json.dumps(obj).encode()).decode()}
 try:body['sha']=api(target+'?ref=codex%2Fvehicle-update-27290801')['sha']
 except subprocess.CalledProcessError:pass
 api(target,'PUT',body)
def summary(b):
 nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=excavator.layout(b)
 return {'nodes':[{'i':i,'name':n[0],'parent':n[1],'at':n[2]} for i,n in enumerate(nodes)],'parts':[{'i':i,'node':nodes[p[0]][0],'material':p[1],'count':p[3]} for i,p in enumerate(parts)]}
models={n:{'native':summary(arc.read(n)),'previous':summary(prev.read(n))} for n in ('machines/excavator.mesh','machines/large_loader.mesh')}
report({'status':'awaiting_reviewed_rebase','models':models})
seen='';deadline=time.time()+3600
while time.time()<deadline:
 try:item=api('contents/development/Rebase-27290801.py?ref=codex%2Fvehicle-update-27290801')
 except subprocess.CalledProcessError:time.sleep(10);continue
 if item['sha']==seen:time.sleep(10);continue
 seen=item['sha'];path=ROOT/'Rebase-27290801.py';path.write_bytes(base64.b64decode(item['content']))
 print('REBASE_SOURCE_BLOB='+seen,flush=True)
 try:
  result=runpy.run_path(str(path),run_name='__vehicle_rebase__')['main']()
  report({'status':'success','source_blob':seen,'result':result})
  break
 except Exception:
  error=traceback.format_exc()
  print(error,flush=True)
  report({'status':'needs_revision','source_blob':seen,'error':error,'models':models})
else:raise SystemExit('Reviewed rebase did not finish in time')
