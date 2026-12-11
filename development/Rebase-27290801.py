def main():
 import os,json,subprocess,base64,sys
 from pathlib import Path
 sys.path.insert(0,str(Path(os.environ['GITHUB_WORKSPACE'])/'src'))
 from archive import Archive
 root=Path(os.environ['RUNNER_TEMP'])/'DirtTownUpdate'
 arc=Archive(next((root/'game').rglob('data.pack')),bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a'))
 names=['machines/hauler_rig.toml','machines/large_loader_rig.toml']
 obj={n:arc.read(n).decode() for n in names if n in arc.entries}
 target='repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/rig-review-27290801.json'
 body={'message':'Review current animation rig dependencies','branch':'codex/vehicle-update-27290801','content':base64.b64encode(json.dumps(obj).encode()).decode()}
 subprocess.run(['gh','api','--method','PUT',target,'--input','-'],input=json.dumps(body),check=True,capture_output=True,text=True)
 raise RuntimeError('Rig dependency review prepared; awaiting final rebase source')
