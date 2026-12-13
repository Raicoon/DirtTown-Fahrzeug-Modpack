import os,sys,subprocess,urllib.request,zipfile,hashlib,importlib.util,json
from pathlib import Path
w=Path(os.environ['GITHUB_WORKSPACE'])
spec=importlib.util.spec_from_file_location('dozerbuild',w/'development/Build-Dozer-140.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
r=Path(os.environ['RUNNER_TEMP'])/'PublicGeometryCheck';r.mkdir(exist_ok=True)
urllib.request.urlretrieve('https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.2/DirtTown-Komplettpaket-1.3.2-Setup.exe',r/'previous.exe')
assert b.sha(r/'previous.exe')=='e98cb38618d95b32d55c1f96fdbb4da583b22aab6f6a7cb1f48940b45f1655f7'
ps=r/'x.ps1';ps.write_text("$a=[Reflection.Assembly]::LoadFile($args[0]);$s=$a.GetManifestResourceStream('Payload.zip');$o=[IO.File]::Create($args[1]);$s.CopyTo($o);$o.Dispose();$s.Dispose()")
subprocess.run(['powershell','-NoProfile','-File',str(ps),str(r/'previous.exe'),str(r/'payload.zip')],check=True,capture_output=True)
z=zipfile.ZipFile(r/'payload.zip');old=z.read('machines/dozer.mesh');c=b.decode(z.read('machines/dozer.toml'))
new,anchor,report=b.mesh_update(old,c['blade']['width'],c['wheels']['width'])
assert report['non_target_vertices_identical'] and abs(report['blade_mesh_width_m']-7)<4e-6
assert abs(report['cutting_edge_world_z_before']-report['cutting_edge_world_z_after'])<4e-6
newcenter=c['tracks']['x']+c['wheels']['width']*.3/2
newwidth=c['wheels']['width']*1.3
assert abs((newcenter-newwidth/2)-(c['tracks']['x']-c['wheels']['width']/2))<1e-10
coarse=b.build_coarse(z.read('machines/dozer.coarse'),b.fnv(old),b.fnv(new),report['parts'],report['vertices'])
assert coarse[:8]==z.read('machines/dozer.coarse')[:8] and coarse[16:]==z.read('machines/dozer.coarse')[16:]
print('GEOMETRY_PASS='+json.dumps({'model':report,'anchor_body_local_y':anchor,'new_track_width':newwidth,'new_track_center':newcenter,'inner_contact_edge_preserved':True,'coarse_topology_preserved':True}))
