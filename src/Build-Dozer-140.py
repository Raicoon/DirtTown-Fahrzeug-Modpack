"""Dozer-only upgrade of the 1.3.2 complete pack; isolated build and restore checks."""
import os,sys,json,zipfile,hashlib,subprocess,struct,math,base64,copy,urllib.request
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'Dozer140';WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
from asset_helpers import build_pack,build_coarse,dump_toml,fnv
from generators import excavator as ex
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
VANILLA='5e8abf264947f3e25e741cf5937c1a087e21cb69e4c560aa150173dbacf9fe28'
GAME_EXE='669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'
OLD_PACK='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d'
BRANCH='codex/dozer-upgrade-140'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(b):return __import__('tomllib').loads(b.decode('utf-8-sig'))
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def near(a,b,t=4e-6):return all(abs(x-y)<=t for x,y in zip(a,b))
def mesh_update(b,width,oldtrackwidth):
 nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=ex.layout(b)
 blade_names={'d5_blade_geo','ext_blade_end_left','ext_blade_end_right'}
 selected={i for i,n in enumerate(nodes) if n[0] in blade_names}
 assert len(selected)==3
 blade_parent=nodes[next(i for i,n in enumerate(nodes) if n[0]=='d5_blade_geo')][1]
 assert all(nodes[i][1]==blade_parent for i in selected)
 blade_vertices=set();track_vertices=set();owners={}
 for part in parts:
  node,mat,first,count,base=part
  for index in struct.unpack_from('<'+str(count)+'I',b,io+first*4):
   v=base+index
   if v in owners:assert owners[v]==node
   owners[v]=node
   if node in selected:blade_vertices.add(v)
   if nodes[node][0].startswith(('track_left_','track_right_','wheel_left_','wheel_right_')):track_vertices.add(v)
 assert blade_vertices and track_vertices and not blade_vertices&track_vertices
 def wp(v):
  n=owners[v];return ex.add(world[n],ex.rotate(rots[n],struct.unpack_from('<3f',b,vo+28*v)))
 cloud=[wp(v) for v in blade_vertices];floor=min(p[2] for p in cloud)
 anchor=floor-world[blade_parent][2]
 W=7.0/width;H=1.25;T=1.30;shift=oldtrackwidth*(T-1)/2
 result=bytearray(b);desired=list(world)
 for i,(name,parent,t,q) in enumerate(nodes):
  if i in selected:
   assert near(rots[i],(0,0,0,1))
   desired[i]=(world[i][0],world[i][1]*W,floor+(world[i][2]-floor)*H)
  elif name.startswith(('track_left_','track_right_','wheel_left_','wheel_right_')):
   assert abs(rots[i][0])<1e-6 and abs(rots[i][2])<1e-6
   desired[i]=(world[i][0],world[i][1]+math.copysign(shift,world[i][1]),world[i][2])
 for i,(name,parent,t,q) in enumerate(nodes):
  if near(desired[i],world[i],1e-12) and (parent<0 or near(desired[parent],world[parent],1e-12)):continue
  p=ex.inv(rots[parent],ex.sub(desired[i],desired[parent])) if parent>=0 else desired[i]
  struct.pack_into('<3f',result,24+64*i+36,*p)
 for v in blade_vertices|track_vertices:
  n=owners[v];p=wp(v);f=(1,W,H) if v in blade_vertices else (1,T,1)
  if v in blade_vertices:dest=(p[0],p[1]*W,floor+(p[2]-floor)*H)
  else:
   center=world[n][1];dest=(p[0],desired[n][1]+(p[1]-center)*T,p[2])
  local=ex.inv(rots[n],ex.sub(dest,desired[n]))
  normal=struct.unpack_from('<3f',b,vo+28*v+12)
  nw=ex.rotate(rots[n],normal);nnorm=ex.inv(rots[n],tuple(x/s for x,s in zip(nw,f)))
  length=math.sqrt(sum(x*x for x in nnorm));assert length>1e-8
  struct.pack_into('<6f',result,vo+28*v,*local,*(x/length for x in nnorm))
 assert b[:24]==result[:24] and b[po:vo]==result[po:vo] and b[io:]==result[io:]
 changed_vertices=blade_vertices|track_vertices
 for v in range(nv):
  o=vo+28*v
  assert b[o+24:o+28]==result[o+24:o+28]
  if v not in changed_vertices:assert b[o:o+28]==result[o:o+28]
 out=bytes(result);newlayout=ex.layout(out)
 newworld,newrots=newlayout[8],newlayout[9]
 newpoints=[ex.add(newworld[owners[v]],ex.rotate(newrots[owners[v]],struct.unpack_from('<3f',out,vo+28*v))) for v in blade_vertices]
 assert abs(min(p[2] for p in newpoints)-floor)<4e-6
 assert abs(max(p[1] for p in newpoints)-min(p[1] for p in newpoints)-7)<4e-6
 # Per-shoe lateral geometry and unchanged inside edge, accounting for node rotations.
 oldby={};newby={}
 for v in track_vertices:
  n=owners[v]
  oldby.setdefault(n,[]).append(wp(v)[1])
  q=ex.add(newworld[n],ex.rotate(newrots[n],struct.unpack_from('<3f',out,vo+28*v)))
  newby.setdefault(n,[]).append(q[1])
 for n,vals in oldby.items():
  if max(vals)-min(vals)>1e-4:
   assert math.isclose((max(newby[n])-min(newby[n]))/(max(vals)-min(vals)),T,rel_tol=1e-4)
 return out,anchor,{'nodes':nn,'parts':np,'vertices':nv,'blade_vertices':len(blade_vertices),'track_vertices':len(track_vertices),'blade_mesh_width_m':max(p[1] for p in newpoints)-min(p[1] for p in newpoints),'cutting_edge_world_z_before':floor,'cutting_edge_world_z_after':min(p[2] for p in newpoints),'track_width_multiplier':T,'blade_height_multiplier':H,'non_target_vertices_identical':True}
def technical_diff(native,payload):
 out=[]
 def equal(a,b):
  if type(a) in (int,float) and type(b) in (int,float):return math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10)
  return a==b
 def raw(v):return json.dumps(v,ensure_ascii=False)
 def walk(a,b,path,file):
  if isinstance(a,dict) and isinstance(b,dict):
   for k in sorted(a.keys()|b.keys()):
    if k not in a or k not in b:out.append({'Setting':file+' :: '+path+'.'+k,'Before':raw(a.get(k)),'After':raw(b.get(k)),'Note':'Technischer Konfigurationswert.'})
    else:walk(a[k],b[k],(path+'.' if path else '')+k,file)
  elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b) and all(isinstance(x,dict) for x in a+b):
   for i,(x,y) in enumerate(zip(a,b)):walk(x,y,path+'['+str(i)+']',file)
  elif not equal(a,b):out.append({'Setting':file+' :: '+path,'Before':raw(a),'After':raw(b),'Note':'Technischer Konfigurationswert; Arrays vollständig in der Detailanzeige.'})
 for n,b in sorted(payload.items()):
  if n.endswith('.toml'):walk(decode(native.read(n)),decode(b),'',n)
 return out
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
 urllib.request.urlretrieve('https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.2/DirtTown-Komplettpaket-1.3.2-Setup.exe',previous)
 assert sha(previous)=='e98cb38618d95b32d55c1f96fdbb4da583b22aab6f6a7cb1f48940b45f1655f7'
 resources=ROOT/'resources';resources.mkdir(exist_ok=True)
 ps=ROOT/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);foreach($n in @('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt','Aenderungen.json')){$s=$a.GetManifestResourceStream($n);$o=[IO.File]::Create((Join-Path $args[1] $n));$s.CopyTo($o);$o.Dispose();$s.Dispose()}""")
 subprocess.run(['powershell','-NoProfile','-File',str(ps),str(previous),str(resources)],check=True,capture_output=True)
 z=zipfile.ZipFile(resources/'Payload.zip');payload={n:z.read(n) for n in z.namelist()};z.close();prior=dict(payload)
 spec=json.loads((resources/'ModManifest.json').read_text(encoding='utf-8-sig'))
 assert spec['ModdedPackSha256']==OLD_PACK and len(payload)==36
 arc=Archive(pack,KEY);oldfixture=ROOT/'previous.pack';build_pack(arc,payload,oldfixture);assert sha(oldfixture)==OLD_PACK
 c=decode(payload['machines/dozer.toml']);before=copy.deepcopy(c)
 assert c['drive']['power']==450000 and c['drive']['rimpull']==900000 and math.isclose(c['blade']['width'],5.1) and math.isclose(c['blade']['height'],2)
 oldmesh=payload['machines/dozer.mesh'];mesh,anchor,model=mesh_update(oldmesh,c['blade']['width'],c['wheels']['width'])
 c['drive']['power']=810000;c['drive']['rimpull']=1620000
 c['blade']['width']=7.0;c['blade']['height']=2.5
 c['blade']['profile']=[[anchor+(y-anchor)*1.25,z] for y,z in c['blade']['profile']]
 for eye in c.get('recovery',[]):
  if eye.get('unit')==2:eye['at'][0]*=7/5.1;eye['at'][1]=anchor+(eye['at'][1]-anchor)*1.25
 c['tracks']['x']+=(c['wheels']['width']*.30)/2;c['wheels']['width']*=1.30
 # Keep masses and terrain compaction/shear/rolling constants unchanged.
 assert c['body']['mass']==before['body']['mass'] and c['blade']['mass']==before['blade']['mass']
 assert c['soil']==before['soil'] and c['wheels']['wear']==before['wheels']['wear'] and c['wheels']['shear_gain']==before['wheels']['shear_gain']
 h=fnv(mesh);nn,np,nv,ni,*_=ex.layout(mesh)
 w=decode(payload['machines/dozer.walk.toml']);w['mesh_hash']=f'{h:016x}'
 for row in w['hull']:
  if row['body']==2 and (row['part']=='d#_blade_geo' or row['part'].startswith('ext_blade_end_')):
   row['points']=[v*(7/5.1) if i%3==0 else anchor+(v-anchor)*1.25 if i%3==1 else v for i,v in enumerate(row['points'])]
 payload.update({'machines/dozer.mesh':mesh,'machines/dozer.toml':dump_toml(c),'machines/dozer.walk.toml':dump_toml(w),'machines/dozer.coarse':build_coarse(payload['machines/dozer.coarse'],fnv(oldmesh),h,np,nv)})
 changed=sorted(n for n in payload if payload[n]!=prior[n])
 assert changed==['machines/dozer.coarse','machines/dozer.mesh','machines/dozer.toml','machines/dozer.walk.toml']
 assert all(payload[n]==prior[n] for n in prior if n not in changed)
 # Verify config delta exactly, including no accidental steering/attachment changes.
 config_changes=technical_diff(arc,{'machines/dozer.toml':payload['machines/dozer.toml']})
 assert c['blade']['angle_max_deg']==24 and c['arm']==before['arm']
 target=ROOT/'new.pack';build_pack(arc,payload,target);check=Archive(target,KEY)
 for n in arc.entries:assert check.read(n)==(payload[n] if n in payload else arc.read(n)),n
 spec.update(Version='1.4.0',PreviousPackSha256=OLD_PACK,LegacyPackSha256='b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446',AcceptedPackSha256=[VANILLA,OLD_PACK,'b47463a75192c309d02469bcba624c3c616c4a8f0d41d77e0e598b52f2c20446'],ModdedPackSha256=sha(target),Files=[{'Name':n,'Size':len(b),'Sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(payload.items())])
 (resources/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
 with zipfile.ZipFile(resources/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):z.writestr(n,b)
 doc=json.loads((resources/'Aenderungen.json').read_text(encoding='utf-8-sig'))
 for row in doc['Sections'][1]['Rows']:
  updates={'Schildbreite':('7 m','Vorher im Paket: 5,10 m. Jetzt 7,00 m; Modell, Kollisionshüllen und Arbeitsbreite passend geändert.'),'Schildhöhe':('2,5 m','Vorher im Paket: 2,00 m. Vergrößerung nach oben; unterste Modell-Schneidkante bleibt auf derselben Höhe.'),'Motorleistung':('810 kW','Vorher im Paket: 450 kW; zusätzlich +80 %.'),'Zug-/Schubkraft':('1620 kN','Vorher im Paket: 900 kN; zusätzlich +80 % konfigurierter Maximalwert. Tatsächlicher Schub hängt auch von Boden und Grip ab.')}
  if row['Setting'] in updates:row['After'],row['Note']=updates[row['Setting']]
 for setting,path,unit,note in [('Kettenbreite','wheels.width','m','30 % breiter als im bisherigen Paket; größere Aufstandsfläche bei unveränderter Masse.'),('Kettenmitte seitlich','tracks.x','m','Außen um die halbe zusätzliche Kettenbreite versetzt; bisherige innere Kettenkante bleibt erhalten.')]:
  a,b=path.split('.');native=decode(arc.read('machines/dozer.toml'))
  doc['Sections'][1]['Rows'].append({'Setting':setting,'Before':str(native[a][b]).replace('.',',')+' '+unit,'After':format(c[a][b],'.7g').replace('.',',')+' '+unit,'Note':note})
 doc['Sections'][1]['Intro']='1.4.0: 810 kW, 1620 kN, Schild 7,00 × 2,50 m und 30 % breitere Ketten gegenüber 1.3.1/1.3.2. Wirkung auf Einsinken im Spiel noch ungeprüft.'
 doc['Sections'][0]['Rows']=[r for s in doc['Sections'][1:] for r in s['Rows']]
 doc['Overview']=doc['Overview'].replace('Installer-Version 1.3.2 · Fahrzeugdaten 1.3.1','Installer-Version 1.4.0 · Fahrzeugdaten 1.4.0').replace('Diese EXE zeigt jetzt alle Fahrzeugänderungen ausführlich. Die Fahrzeugdaten sind gegenüber 1.3.1 unverändert.','In 1.4.0 wird ausschließlich der Bulldozer geändert. Alle anderen Fahrzeug-/Werkzeugdaten bleiben identisch zu 1.3.1/1.3.2.').replace('Schild 5,10 × 2,00 m, 450 kW und 900 kN; stärkere Hydraulik und angepasster Kettengrip.','Schild 7,00 × 2,50 m, 810 kW und 1620 kN. Gegenüber dem bisherigen Paket: +80 % Motorleistung und maximale Zugkraft, 30 % breitere Ketten mit passendem Modell und Bodenkontakt. Schneidkante beim Vergrößern nicht abgesenkt, Masse unverändert. Breitere Aufstandsfläche soll das Einsinken vermindern; tatsächliche Wirkung noch im Spiel prüfen.')
 doc['History']=doc['History'].replace('VERSIONSVERLAUF\n\n','VERSIONSVERLAUF\n\n1.4.0 – Nur Bulldozer: 810 kW / 1620 kN, Schild 7,00 × 2,50 m, breitere Ketten\nMotorleistung und maximale Zugkraft +80 % gegenüber 1.3.1/1.3.2. Kettenbreite +30 % bei gleicher Masse; Schneidkante in der Modellgeometrie auf vorheriger Höhe. Alle übrigen Paketressourcen unverändert. Keine automatische Geradeaushilfe und keine Änderung persönlicher Tastenbelegungen.\n\n')
 doc['Technical']=technical_diff(arc,payload)
 doc['Checks']='PRÜFUNGEN 1.4.0\n\nModell/Kollisions-/LOD-Bezüge, 7-m-Modellbreite, erhaltene Schneidkantenhöhe, 30-%-Kettengeometrie, unveränderte andere 32 Payload-Ressourcen, Archivintegrität und Erhalt aller 787 nativen Ressourcen außerhalb des Pakets geprüft.\nInstallation, echte Aktualisierung von Fahrzeugdaten 1.3.1/1.3.2, Wiederholung, exakte Original-Wiederherstellung und Schutzprüfungen auf isolierten Kopien geprüft. UI-Suchfilter und TXT-Inhalt geprüft.\n\nNicht im Spiel geprüft: tatsächliche Erd-Schubmasse, Einsinken/Spurbildung, Lenkverhalten, Straßenbeschädigung und Zwei-PC-Mehrspieler. Größere Aufstandsfläche bei gleicher Masse reduziert rechnerisch den statischen Flächendruck auf ca. 76,9 % des vorherigen Werts; dies ist keine Messung der Spurtiefe.\n\nDATEIEN IM PAKET\n'+'\n'.join(f['Name']+' — '+str(f['Size'])+' Bytes' for f in spec['Files'])+'\n\nZielarchiv SHA-256:\n'+spec['ModdedPackSha256']
 full=doc['Overview']+'\n\n'
 for sec in doc['Sections'][1:]:
  full+=sec['Title'].upper()+'\n'+sec['Intro']+'\n'
  for row in sec['Rows']:full+=row['Setting']+'\n  Original: '+row['Before']+'\n  Im Paket: '+row['After']+'\n  '+row['Note']+'\n'
 full+='\n'+doc['History']+'\n'+doc['Checks'];doc['FullText']=full
 (resources/'Aenderungen.json').write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
 (resources/'LIESMICH.txt').write_text(full,encoding='utf-8')
 source=ROOT/'source';source.mkdir(exist_ok=True)
 setup=(WORK/'src/Setup.cs').read_text()
 setup=setup.replace('1.3.2','1.4.0').replace('1.3.1','1.4.0').replace('Fahrzeugdaten unverändert gegenüber 1.4.0.','Fahrzeugdaten 1.4.0; nur Bulldozer geändert.').replace('Fahrzeugpaket 1.3.0 dieses Builds.','Fahrzeugpakete 1.3.0 bis 1.3.2 dieses Builds.')
 tests=(WORK/'src/InstallerTests.cs').read_text().replace('1.3.0 -> 1.3.1','1.3.1 / Installer 1.3.2 -> 1.4.0').replace('"1.3.0 upgrade failed"','"1.3.1 upgrade failed"')
 psbuild=(WORK/'src/Build-Setup.ps1').read_text().replace('1.3.2','1.4.0')
 for n,b in {'Setup.cs':setup.encode(),'InstallerTests.cs':tests.encode(),'Build-Setup.ps1':psbuild.encode(),'app.manifest':(WORK/'src/app.manifest').read_bytes(),'Aenderungen.json':(resources/'Aenderungen.json').read_bytes(),'LIESMICH.txt':full.encode(),'Build-Dozer-140.py':Path(__file__).read_bytes()}.items():(source/n).write_bytes(b)
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in source.iterdir():z.write(p,'Quellcode/'+p.name)
  for p in (WORK/'src').rglob('*.py'):z.write(p,'Quellcode/python/'+str(p.relative_to(WORK/'src')).replace('\\','/'))
 dist=ROOT/'dist';dist.mkdir(exist_ok=True);installer=dist/'DirtTown-Komplettpaket-1.4.0-Setup.exe'
 csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 args=[str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/codepage:65001','/out:'+str(installer),'/win32manifest:'+str(source/'app.manifest')]
 for d in ('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll'):args+=['/reference:'+d]
 for n in ('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt','Aenderungen.json'):args+=['/resource:'+str(resources/n)+','+n]
 args +=[str(source/'Setup.cs'),str(source/'InstallerTests.cs')]
 subprocess.run(args,check=True)
 fixture=ROOT/'fixture.json';fixture.write_text(json.dumps([{'path':str(pack),'sha256':VANILLA,'previous':str(oldfixture)}]))
 testroot=ROOT/'tests';testroot.mkdir(exist_ok=True)
 subprocess.run([str(installer),'--self-test',str(testroot),str(fixture)],check=True)
 (dist/'installer-tests.txt').write_bytes((testroot/'Setup-Pruefbericht.txt').read_bytes())
 subprocess.run([str(installer),'--ui-check',str(dist/'ui-tests.txt')],check=True)
 subprocess.run([str(installer),'--preview-details',str(dist/'Installer-Details.png')],check=True)
 (dist/'Alle-Aenderungen.txt').write_text(full,encoding='utf-8-sig')
 for n in ('ModManifest.json','Aenderungen.json'):(dist/n).write_bytes((resources/n).read_bytes())
 with zipfile.ZipFile(dist/'DirtTown-Komplettpaket-1.4.0-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in source.iterdir():z.write(p,p.name)
 result={'version':'1.4.0','game_build':'27290801','installer_sha256':sha(installer),'installer_size':installer.stat().st_size,'target_sha256':spec['ModdedPackSha256'],'previous_sha256':OLD_PACK,'changed_resources':changed,'other_payload_resources_identical':32,'native_resources_preserved':len(arc.entries)-36,'power_kw':810,'rimpull_kn':1620,'blade_width_m':7,'blade_height_m':2.5,'track_width_m':c['wheels']['width'],'track_center_m':c['tracks']['x'],'static_pressure_ratio_vs_previous':1/1.3,'masses_unchanged':True,'terrain_constants_unchanged':True,'personal_bindings':'unchanged','heading_helper':False,'model':model,'installer_tests':'PASS','ui_tests':'PASS','live_gameplay_tested':False}
 (dist/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 (dist/'SHA256SUMS.txt').write_text(result['installer_sha256']+'  '+installer.name+'\n')
 path='contents/development/dozer-build-result.json'
 current=subprocess.run(['gh','api','repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path+'?ref='+BRANCH],capture_output=True,text=True)
 body={'message':'Record dozer 1.4.0 build validation','branch':BRANCH,'content':base64.b64encode(json.dumps(result).encode()).decode()}
 if current.returncode==0:body['sha']=json.loads(current.stdout)['sha']
 api(path,'PUT',body)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
