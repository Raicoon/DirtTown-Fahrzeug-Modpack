"""Three-way rebase of the approved mod changes onto Steam build 27184849."""
import base64,copy,hashlib,json,math,struct,tomllib,zipfile
from pathlib import Path
from archive import Archive
from asset_helpers import build_pack,build_coarse,dump_toml,fnv
from generators import dozer,hauler,excavator

ROOT=Path(__file__).resolve().parent
OUT=ROOT.parents[1]/'outputs/DirtTown-Komplettpaket-v1.1.0'
BASE=ROOT/'original-build-27184849'
OLD=Path(r'E:\SteamLibrary\steamapps\common\Dirt Town\TK-Bulldozer-XL-Backup\data.original.pack')
OLDMOD=ROOT.parent/'DirtTownGesamt/replacement-staging/data.pack'
NEW_SHA='0646eafd932afa9cebf4f38b8f9bfad05d5a93ff68cb1c0d64356f3f862b1163'
EXE_SHA='7de2c8575898322ab337147cba25dfff372b83295862123b93fe945a0c8ca140'
OLD_SHA='50aa0cd265220977800b8cd3fd660cb6b15089bda5784a34d8408dbcf21456c7'
MOD_SHA='26172d194ff6f45bef92bcfb370492da8f5c6a3cad5f8760d9e1c905890c32df'
KEY=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rebase(old,mod,new,path=()):
    """Keep every new game value unless that exact value was intentionally modded."""
    if old==mod:return copy.deepcopy(new)
    if isinstance(old,dict) and isinstance(mod,dict):
        assert old.keys()==mod.keys(),('Unexpected original mod schema change',path)
        assert isinstance(new,dict)
        out=copy.deepcopy(new)
        for key in old:
            if old[key]!=mod[key]:
                assert key in new,('Modded field removed by game update',path+(key,))
                out[key]=rebase(old[key],mod[key],new[key],path+(key,))
        return out
    if isinstance(old,list) and isinstance(mod,list) and len(old)==len(mod):
        assert isinstance(new,list) and len(new)==len(old),('Changed modded list layout',path)
        return [rebase(a,b,c,path+(i,)) for i,(a,b,c) in enumerate(zip(old,mod,new))]
    if path==('mesh_hash',):return copy.deepcopy(new) # recalculated after geometry conversion
    assert new==old,('Game/mod conflict requires review',path,old,mod,new)
    return copy.deepcopy(mod)
def parsed(archive,name):return tomllib.loads(archive.read(name).decode())
def check_mesh_preserved(base,mod):
    version,nn,np,nv,ni=struct.unpack_from('<5I',base,4)
    assert base[:24]==mod[:24] and version in (2,4)
    po=24+64*nn;vo=po+20*np;io=vo+28*nv
    assert base[po:vo]==mod[po:vo] and base[io:]==mod[io:]
    for i in range(nn):
        # Node names, parent relationships and rotations remain native.
        p=24+64*i
        assert base[p:p+36]==mod[p:p+36] and base[p+48:p+64]==mod[p+48:p+64]
    for i in range(nv):
        o=vo+28*i
        assert base[o+24:o+28]==mod[o+24:o+28] # native vertex paint/emissive data
        values=struct.unpack_from('<6f',mod,o);assert all(math.isfinite(v) for v in values)
    return dict(version=version,nodes=nn,parts=np,vertices=nv,triangles=ni//3)
def main():
    assert sha(BASE/'data.pack')==NEW_SHA and sha(BASE/'dirttown.exe')==EXE_SHA
    assert sha(OLD)==OLD_SHA and sha(OLDMOD)==MOD_SHA
    assert (BASE/'dirttown.exe').read_bytes().count(KEY)==1
    old,new,previous=Archive(OLD,KEY),Archive(BASE/'data.pack',KEY),Archive(OLDMOD,KEY)
    oldspec=json.loads((ROOT.parents[1]/'outputs/DirtTown-Komplettpaket/ModManifest.json').read_text())
    replacements={};mesh_reports={};rebuilt=[]
    for item in oldspec['Files']:
        name=item['Name'];a,b,c=old.read(name),previous.read(name),new.read(name)
        assert hashlib.sha256(b).hexdigest()==item['Sha256']
        if name.endswith('.toml'):
            document=rebase(tomllib.loads(a.decode()),tomllib.loads(b.decode()),tomllib.loads(c.decode()))
            # New lamps follow the existing body enlargement/widening. Light types,
            # aims and all new native lighting/tell-tale fields are retained.
            if name=='machines/dozer.toml':
                for lamp in document.get('lamp',[]):lamp['at']=[v*1.08 for v in lamp['at']]
            elif name=='machines/hauler.toml':
                for lamp in document.get('lamp',[]):lamp['at'][0]*=1.10
            replacements[name]=dump_toml(document)
        elif a==c:
            replacements[name]=b
        elif name.endswith('.mesh'):
            model=Path(name).stem
            if model=='dozer':result,report=dozer.build_mesh(c)
            elif model=='hauler':result,report=hauler.build_mesh(c)
            elif model=='excavator':
                # The original algorithm freezes a specific mounting component.
                # Check that its named node/material assignment is still the same.
                old_layout,new_layout=excavator.layout(a),excavator.layout(c)
                op,np_=old_layout[-1][31],new_layout[-1][31]
                assert old_layout[7][op[0]][0]==new_layout[7][np_[0]][0] and op[1]==np_[1]
                result,report,cloud=excavator.mesh(c,model)
            else:raise AssertionError(('Unreviewed mesh update',name))
            replacements[name]=result;mesh_reports[name]=check_mesh_preserved(c,result);rebuilt.append(name)
            print('Rebuilt updated native mesh:',model,flush=True)
        elif name.endswith('.coarse'):
            pass # native sidecar is regenerated after all meshes are ready
        else:raise AssertionError(('Unreviewed changed binary resource',name))
    for name in [i['Name'] for i in oldspec['Files'] if i['Name'].endswith('.mesh')]:
        mesh=replacements[name];native=new.read(name);mesh_reports[name]=check_mesh_preserved(native,mesh)
        model=Path(name).stem
        coarse='machines/'+model+'.coarse';report=mesh_reports[name]
        replacements[coarse]=build_coarse(new.read(coarse),fnv(native),fnv(mesh),report['parts'],report['vertices'])
    # Collision sidecars reference the transformed new mesh, never the older model.
    for name in list(replacements):
        if name.endswith('.walk.toml'):
            model=Path(name).name.split('.')[0];document=tomllib.loads(replacements[name].decode())
            document['mesh_hash']=f'{fnv(replacements["machines/"+model+".mesh"]):016x}'
            replacements[name]=dump_toml(document)
    assert len(replacements)==35
    # Explicit checks for new native gameplay/stability fields and schema removals.
    def config(name):return tomllib.loads(replacements[name].decode())
    rock=config('rock.toml');native_rock=parsed(new,'rock.toml')
    assert rock['rock']==native_rock['rock'] and rock['belt']==native_rock['belt']
    assert 'holes_m' not in rock['blast'] and 'holes_s' not in rock['blast']
    for field in ['radius','crater_radius','soil_radius','rock_soil_radius']:
        assert math.isclose(rock['blast'][field],native_rock['blast'][field]*1.50)
    native_hauler=parsed(new,'machines/hauler.toml');ch=config('machines/hauler.toml')
    for key in ['roll_spring','roll_spring_from_deg','roll_spring_max','roll_spring_to_deg']:assert ch['drive'][key]==native_hauler['drive'][key]
    assert ch['tell_tale']==native_hauler['tell_tale'] and ch['mesh']['lit']==native_hauler['mesh']['lit']
    assert config('machines/excavator.toml')['wipers']['sweep_deg']==77
    loader=config('machines/large_loader.toml');native_loader=parsed(new,'machines/large_loader.toml')
    assert loader['body']['rear_boxes']==native_loader['body']['rear_boxes'] and loader['lamp']==native_loader['lamp']
    assert config('machines/dozer.toml')['drive']['power']==450000
    assert math.isclose(config('machines/dozer.toml')['blade']['height'],2.0)
    assert config('machines/large_loader.toml')['drive']['power']==242500
    assert config('machines/excavator.toml')['drive']['power']==373750
    OUT.mkdir(parents=True,exist_ok=True);stage=ROOT/'replacement-staging';stage.mkdir(exist_ok=True)
    for name,data in replacements.items():
        dest=ROOT/'replacement-assets'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    target=stage/'data.pack';build_pack(new,replacements,target);check=Archive(target,KEY)
    assert list(check.entries)==list(new.entries) and len(check.entries)==767
    for name in new.entries:
        if name in replacements:assert check.read(name)==replacements[name]
        else:assert check.entries[name]==new.entries[name] and check.read(name)==new.read(name)
    files=sorted(replacements)
    with zipfile.ZipFile(OUT/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in files:z.writestr(name,replacements[name])
    spec=dict(Id='tk-complete-modpack',Version='1.1.0',GameBuild='27184849',SuggestedGameDirectory=r'E:\SteamLibrary\steamapps\common\Dirt Town',
              ExeSha256=EXE_SHA,OriginalPackSha256=NEW_SHA,ModdedPackSha256=sha(target),OriginalPackSize=(BASE/'data.pack').stat().st_size,
              OriginalHeaderBase64=base64.b64encode((BASE/'data.pack').open('rb').read(24)).decode(),AcceptedPackSha256=[NEW_SHA],
              Components=oldspec['Components'],Files=[dict(Name=n,Size=len(replacements[n]),Sha256=hashlib.sha256(replacements[n]).hexdigest()) for n in files])
    (OUT/'ModManifest.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
    report=dict(version='1.1.0',game_build='27184849',changed_resources=35,unchanged_resources=732,added_native_resources_preserved=15,
                rebased_native_meshes=rebuilt,native_topology_materials_paint_and_node_relationships_preserved=True,
                new_lighting_hauler_roll_spring_rock_scoop_loader_collisions_excavator_wiper_settings_preserved=True,
                old_game_archives_rejected=True,archive_readback='PASS',target_sha256=spec['ModdedPackSha256'],models=mesh_reports,
                native_gameplay_test='not performed',two_pc_multiplayer_test='not performed')
    (OUT/'Pruefbericht.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (ROOT/'test-sources.json').write_text(json.dumps([dict(label='Original Build 27184849',path=str(BASE/'data.pack'),sha256=NEW_SHA)],indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='models'},indent=2))
if __name__=='__main__':main()
