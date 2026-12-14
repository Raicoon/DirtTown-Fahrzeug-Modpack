#!/usr/bin/env python3
"""Independent offline checks; deliberately not presented as an in-game test."""
from pathlib import Path
import struct,tomllib,math,json,hashlib,sys,importlib.util
import numpy as np
P=Path("out");M=P/"raicoon_cat_d11";checks=[]
def ok(name,value):
    if not value:raise AssertionError(name)
    checks.append(name)
def rot(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def main():
    man=tomllib.loads((M/"mod.toml").read_text())
    cfg=tomllib.loads((M/"d_eleven.toml").read_text())
    rig=tomllib.loads((M/"d_eleven_rig.toml").read_text())
    ok("Additive unique mod and item IDs",man["id"]=="raicoon_cat_d11" and man["item"]==[dict(id="d_eleven",file="d_eleven.toml")])
    ok("Current native manifest format and updated mod version",man["format"]==2 and man["version"]==103)
    ok("Real forward net engine power 634 kW",cfg["engine"][0]["power"]==634000)
    ok("Total operating mass 106824 kg",sum(b["mass"] for b in cfg["body"])==106824)
    ok("Track gauge and shoe width",cfg["track_pair"][0]["x"]*2==2.896 and cfg["track_pair"][0]["width"]==.710)
    ok("Track wear is an integer",type(cfg["track_pair"][0]["wear"]) is int)
    gears=next(c for c in cfg["control"] if c["name"]=="range")
    drive=cfg["hydrostatic_drive"][0]
    engine=cfg["engine"][0]
    ok("Six BD776-reference gear speeds",gears["positions"]==[.12,.2,.3,.4,.68,1.0] and gears["start"]==2 and
       math.isclose(drive["top_speed"],25/3.6) and "label" not in gears)
    ok("Six engine governor RPM values",engine["governor"]["range_rpm"]==[1150,1280,1410,1540,1670,1800])
    ok("Reference keyboard and gamepad mappings",
       next(c for c in cfg["control"] if c["name"]=="turn")["key"]=="A / D" and
       next(c for c in cfg["control"] if c["name"]=="blade_pitch")["pad"]=="d-pad up / d-pad down" and
       next(c for c in cfg["control"] if c["name"]=="ripper_lift")["pad"]=="RB + RS y")
    ok("Engine voice cylinder count is within game limits",1<=cfg["engine_voice"][0]["cylinders"]<=8)
    body={b["name"]:b for b in cfg["body"]}
    ok("Cut width matches U blade width",body["blade"]["cut"]["face"]["width"]==6.34)
    ok("No global key binding file or stock data payload",all(p.suffix in [".toml",".luau",".mesh",".wav",".jpg"] for p in M.iterdir()))
    d=(M/"d_eleven.mesh").read_bytes()
    magic,version,nn,nr,nv,ni=struct.unpack_from("<4sIIIII",d)
    ok("DIGM2 header and package budgets",magic==b"DIGM" and version==2 and nn<=1024 and nr<=2048 and len(d)<16*1024**2 and ni%3==0)
    off=24;nodes=[];worlds=[];names=set()
    for i in range(nn):
        name,parent,*v=struct.unpack_from("<32si7f",d,off);off+=64
        name=name.split(b"\0")[0].decode()
        ok("Unique valid node "+name,len(name)<=31 and name not in names and -1<=parent<i)
        names.add(name);t=np.array(v[:3]);q=np.array(v[3:])
        ok("Finite normalized transform "+name,np.isfinite(v).all() and abs(np.linalg.norm(q)-1)<1e-5)
        R=rot(q)
        if parent>=0:PR,PT=worlds[parent];T=PR@t+PT;R=PR@R
        else:T=t
        nodes.append(dict(name=name,parent=parent,t=t,q=q));worlds.append((R,T))
    ranges=[struct.unpack_from("<5I",d,off+i*20) for i in range(nr)];off+=nr*20
    vertices=[struct.unpack_from("<3f3f4B",d,off+i*28) for i in range(nv)];off+=nv*28
    idx=struct.unpack_from("<%dI"%ni,d,off);off+=ni*4
    ok("Exact file length without unparsed tail",off==len(d))
    bounds={};triangles=0
    for node,slot,first,count,base in ranges:
        ok("Mesh range bounds",node<nn and slot in range(12) and first+count<=ni and count%3==0)
        points=[]
        for j in range(first,first+count,3):
            ids=[base+k for k in idx[j:j+3]]
            ok("Vertex indices in bounds",all(0<=k<nv for k in ids))
            xyz=np.array([vertices[k][:3] for k in ids]);normal=np.array(vertices[ids[0]][3:6])
            ok("Finite nondegenerate outward triangle in "+nodes[node]["name"]+" at "+str(j),np.isfinite(xyz).all() and np.dot(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]),normal)>1e-12)
            R,T=worlds[node];points.extend(xyz@R.T+T);triangles+=1
        if points:
            arr=np.array(points);name=nodes[node]["name"]
            low,high=arr.min(0),arr.max(0)
            if name in bounds:
                low=np.minimum(low,bounds[name][0]);high=np.maximum(high,bounds[name][1])
            bounds[name]=[low.tolist(),high.tolist()]
    lo,hi=np.array(bounds["blade"])
    ok("Rendered blade envelope is exactly 6.34 m",abs((hi-lo)[0]-6.34)<1e-5)
    ok("Rendered blade height is 2.70 m",abs((hi-lo)[1]-2.70)<1e-5)
    ok("Maximum model height 4.723 m",abs(max(b[1][1] for b in bounds.values())-4.723)<1e-5)
    for b in body.values():ok("Rigid body part exists "+b["name"],b["part"] in names)
    ok("Seat part exists",cfg["seat"][0]["part"] in names)
    ok("All rig references exist",all(t["node"] in names for t in rig["track"]+rig["wheel"]) and
       all(c[k] in names for c in rig["cylinder"] for k in ["base","end","barrel","shaft"]))
    ok("46 unique moving shoes per side",len(rig["track"])==92 and all(sum(t["side"]==s for t in rig["track"])==46 for s in [-1,1]))
    length=rig["path"]["length"];pts=np.array(rig["path"]["points"])
    measured=sum(np.linalg.norm(pts[(i+1)%len(pts)]-p) for i,p in enumerate(pts))
    ok("Closed rig path length",abs(measured-length)<1e-8)
    for s in [-1,1]:
        phases=sorted(t["phase_m"] for t in rig["track"] if t["side"]==s)
        ok("Constant track shoe spacing",np.allclose(np.diff(phases),length/46))
    # Kinematic limits: full lifting motion and useful rear ripper clearance.
    pivot=np.array(cfg["joint"][0]["at"]);a=math.radians(cfg["joint"][0]["max_deg"])
    R=rot([-math.sin(a/2),0,0,math.cos(a/2)])
    blade_end=R@(np.array([0,1.18,4.52])-pivot)+pivot
    ok("Blade lift raises cutting edge by more than 1.5 m",blade_end[1]-1.18>1.5)
    # Pinned external first-pass checker; no stock meshes downloaded.
    spec=importlib.util.spec_from_file_location("dt_check",P/"dt_check.py");checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    report=checker.check_mod(str(M))
    ok("Community native-format first-pass checker",not report.errors)
    from PIL import Image
    im=Image.open(M/"d_eleven.jpg")
    ok("Station thumbnail baseline JPEG 640x480",im.size==(640,480) and im.format=="JPEG" and not im.info.get("progressive"))
    import wave
    for wav in M.glob("*.wav"):
        with wave.open(str(wav)) as w:ok("PCM mono audio "+wav.name,w.getnchannels()==1 and w.getsampwidth()==2 and 8000<=w.getframerate()<=96000)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(M.iterdir())}
    result=dict(status="offline_checks_passed",in_game_test="NOT_RUN",workshop_upload="NOT_RUN",
        checker_commit="2d7177968963f742551bfb943e6dd79d0b20b256",
        checker_errors=report.errors,checker_notes=report.warnings,
        checks=len(checks),nodes=nn,ranges=nr,vertices=nv,triangles=triangles,mesh_bytes=len(d),
        blade_bounds_m=bounds["blade"],files=hashes,
        limitations=["Game may reject fields/ranges not covered by the community checker.",
                     "Driving, digging, hydraulic motion, sound and multiplayer need a live game test.",
                     "Original simplified D11-inspired geometry, not Caterpillar CAD.",
                     "Ripper is articulated and collidable; rock fracture behavior is unverified."])
    (P/"validation.json").write_text(json.dumps(result,indent=2))
    (P/"payload.sha256").write_text("\n".join(h+"  "+f for f,h in hashes.items())+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ["files"]},indent=2))
if __name__=="__main__":main()
