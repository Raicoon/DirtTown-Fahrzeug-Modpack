"""Build a hauler replacement while retaining every existing dozer resource."""
import copy
import hashlib
import json
import math
import struct
import tomllib
import zipfile
from pathlib import Path
from archive import Archive, key_from_executable
from asset_helpers import fnv, dump_toml, build_coarse, build_pack

ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT.parents[1]/'outputs/DirtTown-Muldenkipper'
ASSETS=ROOT/'replacement-assets'
STAGING=ROOT/'replacement-staging'
GAME=Path(r'E:\SteamLibrary\steamapps\common\Dirt Town')
BASE_HASH='4172841f02239c8f90a875fdd7547849835b3cded0634b587725ad384c495004'
EXE_HASH='2c00bcf74f0c00ba3afa26fb5290cf8ffe9e77e64d12885ad0e3b2d5cff731ee'
WIDTH=1.25
LENGTH=1.0
TRACK=1.10
DROP=0.12
FILES=['machines/hauler.coarse','machines/hauler.mesh','machines/hauler.toml','machines/hauler.walk.toml']

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return (w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z)

def rotate(q,v):
    qn=(-q[0],-q[1],-q[2],q[3])
    return qmul(qmul(q,(*v,0)),qn)[:3]

def inverse_rotate(q,v):return rotate((-q[0],-q[1],-q[2],q[3]),v)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(v,f):return tuple(x*y for x,y in zip(v,f))

def build_config(native):
    c=copy.deepcopy(native)
    c['body']['mass_front']=10000
    c['body']['mass_rear']=6500
    for key in ['front_half','rear_half','cab_half','cab_offset','cab_seat']:
        c['body'][key][0]*=TRACK
    for key in ['front_nose','rear_nose']:c['body'][key][0]*=TRACK
    for key in ['front_boxes','rear_boxes']:
        for box in c['body'][key]:
            box['center'][0]*=TRACK;box['half'][0]*=TRACK
    c['wheels']['track']*=TRACK
    c['wheels']['width']*=TRACK
    c['wheels']['mass']=440
    # Raise the wheel/bogie mounts relative to the chassis to lower the chassis
    # over the contact-supported wheels. Do not add an unrecognised com_y key.
    c['wheels']['axle_y']+=DROP
    c['bogie']['y']+=DROP
    c['bogie']['x']*=TRACK
    for key in ['suspension_freq','tyre_freq']:c['wheels'][key]=2.5
    for key in ['suspension_damping','tyre_damping']:c['wheels'][key]=0.85
    c['drive']['power']=225000
    c['drive']['rimpull']=210000
    c['drive']['steer_rate']=0.45
    c['drive']['roll_max_deg']=12
    c['drive']['flood_center'][0]*=TRACK
    c['drive']['flood_half'][0]*=TRACK
    b=c['bed']
    for key in ['floor_half_width','rail_half_width']:b[key]*=WIDTH
    for key in ['front_z','chute_z','lip_z','tip_lever']:b[key]*=LENGTH
    b['front_lean_deg']=math.degrees(math.atan(math.tan(math.radians(b['front_lean_deg']))*LENGTH))
    b['mass']=3750
    b['tip_force']=400000
    b['tip_rate']=0.22
    t=c['tailgate']
    for key in ['pivot','chain_eye','chain_anchor','foot','bend','top']:
        t[key]=list(scale(t[key],(WIDTH,1,LENGTH)))
    t['half_width']*=WIDTH
    t['chain_slack']*=max(WIDTH,LENGTH)
    for point in c['recovery']:point['at'][0]*=TRACK
    c['tow']['hitch'][0]*=TRACK
    c['warning_light']['at'][0]*=TRACK
    return c

def build_mesh(original):
    if original[:4]!=b'DIGM':raise ValueError('Not a DIGM mesh')
    version,nn,np,nv,ni=struct.unpack_from('<5I',original,4)
    if version!=4:raise ValueError('Unsupported mesh')
    po=24+nn*64;vo=po+np*20;io=vo+nv*28;tail=io+ni*4
    npainter=struct.unpack_from('<I',original,tail)[0]
    if len(original)!=tail+4+32*npainter+4*np:raise ValueError('Unexpected mesh layout')
    nodes=[];world=[];rot=[]
    for i in range(nn):
        o=24+i*64
        name=original[o:o+32].split(b'\0')[0].decode()
        parent,*tq=struct.unpack_from('<i7f',original,o+32)
        t=tuple(tq[:3]);q=tuple(tq[3:])
        if parent>=i:raise ValueError('Mesh hierarchy is not ordered')
        nodes.append((name,parent,t,q))
        world.append(add(world[parent],rotate(rot[parent],t)) if parent>=0 else t)
        rot.append(qmul(rot[parent],q) if parent>=0 else q)
    names={n[0]:i for i,n in enumerate(nodes)}
    pivot=world[names['bed']]
    bed_nodes={names[n] for n in ['bed','tailgate','tip_barrel_l','tip_barrel_r','tip_rod_l','tip_rod_r','tip_sleeve_l','tip_sleeve_r']}
    desired=[add(pivot,scale(sub(p,pivot),(WIDTH,1,LENGTH))) if i in bed_nodes else scale(p,(TRACK,1,1)) for i,p in enumerate(world)]
    result=bytearray(original)
    for i,(name,parent,t,q) in enumerate(nodes):
        new_t=inverse_rotate(rot[parent],sub(desired[i],desired[parent])) if parent>=0 else desired[i]
        struct.pack_into('<3f',result,24+i*64+36,*new_t)
    owner={}
    for i in range(np):
        node,mat,first,count,base=struct.unpack_from('<5I',original,po+i*20)
        if node>=nn or first+count>ni or count%3:raise ValueError('Invalid mesh part')
        for index in struct.unpack_from('<'+str(count)+'I',original,io+first*4):
            v=base+index
            if v>=nv or (v in owner and owner[v]!=node):raise ValueError('Shared vertex has inconsistent transforms')
            owner[v]=node
    for v,node in owner.items():
        o=vo+v*28
        x,y,z,nx,ny,nz,color=struct.unpack_from('<6fI',original,o)
        factors=(WIDTH,1,LENGTH) if node in bed_nodes else (TRACK,1,1)
        p=inverse_rotate(rot[node],scale(rotate(rot[node],(x,y,z)),factors))
        normal=inverse_rotate(rot[node],scale(rotate(rot[node],(nx,ny,nz)),tuple(1/f for f in factors)))
        length=math.sqrt(sum(n*n for n in normal))
        if length<1e-8:raise ValueError('Invalid normal')
        normal=tuple(n/length for n in normal)
        struct.pack_into('<6fI',result,o,*p,*normal,color)
    if original[po:vo]!=result[po:vo] or original[io:]!=result[io:]:raise AssertionError('Topology or paint mappings changed')
    return bytes(result),{'nodes':nn,'parts':np,'vertices':nv,'triangles':ni//3}

def build_walk(native,mesh_hash):
    c=copy.deepcopy(native);c['mesh_hash']=f'{mesh_hash:016x}'
    for hull in c['hull']:
        factors=(WIDTH,1,LENGTH) if hull['body']==2 else (TRACK,1,1)
        hull['points']=[v*factors[i%3] for i,v in enumerate(hull['points'])]
    return c

def main():
    OUTPUT.mkdir(parents=True,exist_ok=True);STAGING.mkdir(exist_ok=True)
    source_path=GAME/'data.pack'
    if sha(GAME/'dirttown.exe')!=EXE_HASH:raise ValueError('Unsupported game executable')
    if sha(source_path)!=BASE_HASH:source_path=GAME/'TK-Muldenkipper-Backup/data.before-hauler.pack'
    if not source_path.exists() or sha(source_path)!=BASE_HASH:raise ValueError('The verified current 1.2 dozer archive is required')
    source=Archive(source_path,key_from_executable(GAME/'dirttown.exe'))
    old_mesh=source.read('machines/hauler.mesh');old_hash=fnv(old_mesh)
    walk=tomllib.loads(source.read('machines/hauler.walk.toml').decode())
    if walk['mesh_hash']!=f'{old_hash:016x}':raise ValueError('Original mesh and hulls disagree')
    native=tomllib.loads(source.read('machines/hauler.toml').decode())
    config=build_config(native)
    mesh,report=build_mesh(old_mesh);mesh_hash=fnv(mesh)
    replacements={'machines/hauler.mesh':mesh,'machines/hauler.toml':dump_toml(config),
        'machines/hauler.walk.toml':dump_toml(build_walk(walk,mesh_hash)),
        'machines/hauler.coarse':build_coarse(source.read('machines/hauler.coarse'),old_hash,mesh_hash,report['parts'],report['vertices'])}
    for name,data in replacements.items():
        path=ASSETS/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    build_pack(source,replacements,STAGING/'data.pack')
    with zipfile.ZipFile(OUTPUT/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as bundle:
        for name in FILES:bundle.writestr(name,replacements[name])
    manifest={'Id':'tk-hauler-upgrade','Version':'1.0.0','GameBuild':'27140130',
        'SuggestedGameDirectory':str(GAME),'ExeSha256':EXE_HASH,'OriginalPackSha256':BASE_HASH,
        'ModdedPackSha256':sha(STAGING/'data.pack'),'PowerKw':225,'BedVolumeScale':WIDTH*LENGTH,
        'BodyDropM':DROP,'TrackScale':TRACK,
        'Files':[{'Name':n,'Sha256':hashlib.sha256(replacements[n]).hexdigest(),'Size':len(replacements[n])} for n in FILES]}
    (OUTPUT/'ModManifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    report.update({'geometry_volume_scale':WIDTH*LENGTH,'bed_width_scale':WIDTH,'bed_length_scale':LENGTH,
        'track_scale':TRACK,'chassis_mount_lowering_target_m':DROP,'measured_center_of_mass_drop_m':None,
        'power_kw_before':native['drive']['power']/1000,'power_kw_after':225,
        'rimpull_kn_before':native['drive']['rimpull']/1000,'rimpull_kn_after':210,
        'tip_force_kn_before':native['bed']['tip_force']/1000,'tip_force_kn_after':400,
        'wheel_axle_y_before':native['wheels']['axle_y'],'wheel_axle_y_after':config['wheels']['axle_y'],
        'bogie_y_before':native['bogie']['y'],'bogie_y_after':config['bogie']['y'],
        'modified_resources':FILES,'base_archive_sha256':BASE_HASH,'modded_archive_sha256':manifest['ModdedPackSha256'],
        'native_game_test':'pending','loaded_rollover_test':'not performed','installed':False})
    (OUTPUT/'Pruefbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
