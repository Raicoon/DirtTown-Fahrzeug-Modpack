"""Expand working tools and balance the excavator on the exact installed mod stack."""
import copy,hashlib,json,math,struct,tomllib,zipfile
from pathlib import Path
from archive import Archive,key_from_executable
from asset_helpers import fnv,dump_toml,build_coarse,build_pack
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parents[1]/'outputs/DirtTown-Bagger-Anbaugeraete'
GAME=Path(r'E:\SteamLibrary\steamapps\common\Dirt Town')
BASE_HASH='06fa2642cd28076804429d8b90c2c534fabaa90ac7eb1155e7ed67ca8faa4f1d'
EXE_HASH='2c00bcf74f0c00ba3afa26fb5290cf8ffe9e77e64d12885ad0e3b2d5cff731ee'
S=1.08
T=1.15
G=1.20
CLAW_ANCHOR=(0,.339,.360)
MODELS=['excavator','planing_bucket','rock_bucket','rock_claw','loader_planing_bucket','loader_rock_bucket']

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return (w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z)
def rotate(q,v):return qmul(qmul(q,(*v,0)),(-q[0],-q[1],-q[2],q[3]))[:3]
def inv(q,v):return rotate((-q[0],-q[1],-q[2],q[3]),v)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mult(a,b):return tuple(x*y for x,y in zip(a,b))
def around(p,anchor,s):return list(add(anchor,mult(sub(p,anchor),(s,)*3)))

def layout(b):
    assert b[:4]==b'DIGM'
    version,nn,np,nv,ni=struct.unpack_from('<5I',b,4);assert version in (2,4)
    po=24+64*nn;vo=po+20*np;io=vo+28*nv;end=io+4*ni
    assert len(b)==end if version==2 else len(b)==end+4+32*struct.unpack_from('<I',b,end)[0]+4*np
    nodes=[];world=[];rots=[]
    for i in range(nn):
        o=24+64*i;name=b[o:o+32].split(b'\0')[0].decode();parent,*tq=struct.unpack_from('<i7f',b,o+32)
        assert parent<i
        t=tq[:3];q=tq[3:];nodes.append((name,parent,t,q))
        world.append(add(world[parent],rotate(rots[parent],t)) if parent>=0 else tuple(t))
        rots.append(qmul(rots[parent],q) if parent>=0 else tuple(q))
    parts=[struct.unpack_from('<5I',b,po+20*i) for i in range(np)]
    return nn,np,nv,ni,po,vo,io,nodes,world,rots,parts

def components(b,part,vo,io):
    node,mat,first,count,base=part;assert count%3==0
    indices=struct.unpack_from('<'+str(count)+'I',b,io+first*4)
    points={base+j:struct.unpack_from('<3f',b,vo+(base+j)*28) for j in set(indices)}
    keys={v:tuple(round(x,5) for x in p) for v,p in points.items()};parent={k:k for k in keys.values()}
    def find(k):
        while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
        return k
    for i in range(0,count,3):
        a,c,d=(find(keys[base+j]) for j in indices[i:i+3]);parent[c]=a;parent[d]=a
    groups={}
    for v,p in points.items():groups.setdefault(find(keys[v]),[]).append(v)
    return points,list(groups.values())

def mesh(b,model):
    nn,np,nv,ni,po,vo,io,nodes,world,rots,parts=layout(b)
    result=bytearray(b);factors={};owners={};frozen=set();working=set();cloud=[]
    for part in parts:
        node,mat,first,count,base=part;name=nodes[node][0]
        # Track-width transformation is expressed in world X, even for rotated
        # shoe and wheel nodes; do not broaden the upperworks/boom/coupler.
        track=model=='excavator' and (name.startswith(('shoe_','wheel_')) or (name=='base' and mat in (1,4)))
        isbucket=name=='bucket' and model!='rock_claw'
        claw=model=='rock_claw' and node!=0
        points,groups=components(b,part,vo,io)
        for group in groups:
            pts=[points[v] for v in group]
            # Mount ears and transverse pins are distinct welded components.
            # Keep their spacing/diameters and their coupler mating faces exact.
            maxx=max(abs(p[0]) for p in pts);maxz=max(p[2] for p in pts);minz=min(p[2] for p in pts)
            if model.startswith('loader_'):mount=mat==3 and maxz<.40
            else:mount=maxx<.31 and maxz<.45 and minz<.10
            if model=='excavator' and part==parts[31]:mount=True
            f=(T,1,1) if track else ((G,)*3 if claw else ((S,)*3 if isbucket and not mount else (1,1,1)))
            for v in group:
                assert v<nv
                if v in factors:assert factors[v]==f
                factors[v]=f;owners[v]=node
                if isbucket:
                    cloud.append((points[v],not mount))
                    (frozen if mount else working).add(v)
    for v,f in factors.items():
        if f==(1,1,1):continue
        o=vo+v*28;node=owners[v];x,y,z,nx,ny,nz,color=struct.unpack_from('<6fI',b,o)
        p=inv(rots[node],mult(rotate(rots[node],(x,y,z)),f))
        normal=inv(rots[node],mult(rotate(rots[node],(nx,ny,nz)),tuple(1/a for a in f)))
        n=math.sqrt(sum(a*a for a in normal));assert n>1e-8
        struct.pack_into('<6fI',result,o,*p,*(a/n for a in normal),color)
    desired=list(world)
    for i,(name,parent,t,q) in enumerate(nodes):
        if model=='excavator' and name.startswith(('shoe_','wheel_')):desired[i]=mult(world[i],(T,1,1))
        elif model=='rock_claw' and i!=0:desired[i]=around(world[i],world[1],G)
    for i,(name,parent,t,q) in enumerate(nodes):
        if desired[i]==world[i] and (parent<0 or desired[parent]==world[parent]):continue
        new=inv(rots[parent],sub(desired[i],desired[parent])) if parent>=0 else desired[i]
        struct.pack_into('<3f',result,24+64*i+36,*new)
    assert result[po:vo]==b[po:vo] and result[io:]==b[io:]
    # Serializing unchanged transforms to float32 must keep them byte exact.
    for v in frozen:assert result[vo+28*v:vo+28*v+28]==b[vo+28*v:vo+28*v+28]
    return bytes(result),{'version':struct.unpack_from('<I',b,4)[0],'nodes':nn,'parts':np,'vertices':nv,'triangles':ni//3,
        'frozen_mount_vertices':len(frozen),'scaled_bucket_vertices':len(working)},cloud

def scale_bucket(b,loader=False,default=False):
    b=copy.deepcopy(b)
    scalar=['width','wall_inset','rim_rise','tooth_pitch','tooth_length','tooth_width','tooth_thickness','tooth_inset','tooth_cut_margin',
            'half_width','depth','wall_height','load_half_width','floor_y','back_z','lip_z']
    for key in scalar:
        if key in b:b[key]*=S
    for key in ['profile','guard_back','guard_front','strike_lip']:
        if key in b:
            b[key]=[[v*S for v in p] for p in b[key]] if key=='profile' else [v*S for v in b[key]]
    if 'mass' in b:b['mass']=round(b['mass']*S**3)
    if 'shell' in b:b['shell']=[[v*S if i<6 else v for i,v in enumerate(box)] for box in b['shell']]
    if 'panels' in b:
        # All loader variants end with the identical sixteen coupler-ear panels.
        assert loader and len(b['panels'])>=16
        for panel in b['panels'][:-16]:
            for key in ['center','half']:panel[key]=[v*S for v in panel[key]]
    # pins and bracket_mass deliberately unchanged.
    return b

def excavator_config(native):
    c=copy.deepcopy(native)
    c['body']['mass']*=1.10
    c['body']['com_y']-=.20
    c['body']['house_com'][1]-=.30
    c['body']['house_com'][2]-=.20
    c['body']['base_half'][0]*=T
    c['tracks']['x']*=T;c['wheels']['width']*=T
    for key in ['power','rimpull']:c['drive'][key]*=1.25
    c['arm']['pump_power']*=1.25
    for key in ['boom_force','stick_force','bucket_force']:c['arm'][key]*=1.35
    c['bucket']=scale_bucket(c['bucket'],default=True)
    return c

def claw_config(native):
    c=copy.deepcopy(native);b=c['bucket'];a=c['claw']
    b['width']*=G
    # The stationary mounting block and its pins/shell remain stock. Envelopes
    # and the full moving assembly scale about the original rotor bearing.
    b['profile']=[[CLAW_ANCHOR[2]+(z-CLAW_ANCHOR[2])*G,CLAW_ANCHOR[1]+(y-CLAW_ANCHOR[1])*G] for z,y in b['profile']]
    for key in ['back_z','lip_z']:b[key]=CLAW_ANCHOR[2]+(b[key]-CLAW_ANCHOR[2])*G
    for key in ['guard_back','guard_front']:b[key]=[CLAW_ANCHOR[2]+(b[key][0]-CLAW_ANCHOR[2])*G,b[key][1]*G]
    b['strike_lip']=[b['lip_z'],0]
    for key in ['pivots','ram_base','ram_rod']:a[key]=[around(p,CLAW_ANCHOR,G) for p in a[key]]
    for key in ['rotor_boxes','jaw_a_boxes','jaw_b_boxes']:
        a[key]=[around(box[:3],CLAW_ANCHOR,G)+[v*G for v in box[3:6]]+box[6:] for box in a[key]]
    for key in ['rotor_mass','jaw_a_mass','jaw_b_mass','catch_mass']:a[key]=round(a[key]*G**3)
    a['bridge_m']*=G
    for hose in c['hose']:
        if hose['from'].startswith('claw_'):
            for key in ['at','to_at']:hose[key]=[v*G for v in hose[key]]
            hose['length']*=G;hose['radius']*=G
    return c

def walk(native,mesh_hash,excavator=False):
    c=copy.deepcopy(native);c['mesh_hash']=f'{mesh_hash:016x}'
    for hull in c['hull']:
        if excavator:
            if hull['part']=='base' or hull['part'].startswith(('shoe_','wheel_')):
                hull['points']=[v*T if i%3==0 else v for i,v in enumerate(hull['points'])]
        else:hull['points']=[v*S for v in hull['points']]
    return c

def main():
    OUT.mkdir(parents=True,exist_ok=True);stage=ROOT/'replacement-staging';stage.mkdir(exist_ok=True)
    source_path=GAME/'data.pack'
    if sha(source_path)!=BASE_HASH:source_path=GAME/'TK-Bagger-Anbaugeraete-Backup/data.before-excavator-tools.pack'
    assert sha(source_path)==BASE_HASH and sha(GAME/'dirttown.exe')==EXE_HASH,'Unsupported current game archive'
    source=Archive(source_path,key_from_executable(GAME/'dirttown.exe'));replacements={};reports={}
    for model in MODELS:
        prefix='machines/'+model;old=source.read(prefix+'.mesh');oldhash=fnv(old)
        new,report,cloud=mesh(old,model);newhash=fnv(new)
        replacements[prefix+'.mesh']=new
        replacements[prefix+'.coarse']=build_coarse(source.read(prefix+'.coarse'),oldhash,newhash,report['parts'],report['vertices'])
        native=tomllib.loads(source.read(prefix+'.toml').decode())
        if model=='excavator':c=excavator_config(native)
        elif model=='rock_claw':c=claw_config(native)
        else:
            c=copy.deepcopy(native);c['bucket']=scale_bucket(c['bucket'],model.startswith('loader_'))
            if 'attachments' in c:c['attachments']['bucket_mass']=round(c['attachments']['bucket_mass']*S**3)
            for eye in c.get('bucket_eyes',{}).get('recovery',[]):eye['at']=[v*S for v in eye['at']]
        replacements[prefix+'.toml']=dump_toml(c)
        if model=='excavator':
            for suffix in ['.walk.toml','.excavator_bucket.walk.toml']:
                nativewalk=tomllib.loads(source.read(prefix+suffix).decode());assert nativewalk['mesh_hash']==f'{oldhash:016x}'
                replacements[prefix+suffix]=dump_toml(walk(nativewalk,newhash,suffix=='.walk.toml'))
        reports[model]=report
        print('Built '+model,flush=True)
    for name,data in replacements.items():
        p=ROOT/'replacement-assets'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    files=sorted(replacements);build_pack(source,replacements,stage/'data.pack')
    with zipfile.ZipFile(OUT/'Payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in files:z.writestr(name,replacements[name])
    manifest={'Id':'tk-excavator-tools-upgrade','Version':'1.0.0','GameBuild':'27140130','SuggestedGameDirectory':str(GAME),
        'ExeSha256':EXE_HASH,'OriginalPackSha256':BASE_HASH,'ModdedPackSha256':sha(stage/'data.pack'),
        'Files':[{'Name':n,'Sha256':hashlib.sha256(replacements[n]).hexdigest(),'Size':len(replacements[n])} for n in files]}
    (OUT/'ModManifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    report={'models':reports,'bucket_dimension_scale':S,'bucket_geometric_volume_scale':S**3,'claw_working_dimension_scale':G,
        'excavator_power_kw_before':299,'excavator_power_kw_after':373.75,'pump_kw_before':161,'pump_kw_after':201.25,
        'undercarriage_and_track_width_scale':T,'configured_base_com_y_before':-.279,'configured_base_com_y_after':-.479,
        'configured_upperworks_com_y_before':1.1253,'configured_upperworks_com_y_after':.8253,
        'configured_upperworks_com_z_before':-1.5066,'configured_upperworks_com_z_after':-1.7066,
        'base_mass_parameter_before_kg':31500,'base_mass_parameter_after_kg':34650,
        'native_loaded_center_of_mass_measurement':'not performed','native_loaded_stability_test':'not performed',
        'control_bindings':'unchanged','prior_mods':'dozer, hauler and large-loader resources preserved',
        'modified_resources':files,'base_archive_sha256':BASE_HASH,'modded_archive_sha256':manifest['ModdedPackSha256'],'installed':False}
    (OUT/'Pruefbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'files':len(files),'target_sha256':manifest['ModdedPackSha256']},indent=2))

if __name__=='__main__':main()
