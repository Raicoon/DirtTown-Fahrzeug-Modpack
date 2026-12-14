#!/usr/bin/env python3
"""Original procedural D11-inspired model. Coordinates: X left, Y up, Z forward.
No stock meshes, downloaded logos, textures or third-party vehicle assets."""
import math, struct, json, wave
from pathlib import Path
import numpy as np
OUT=Path("out"); MOD=OUT/"raicoon_cat_d11"
YELLOW=(238,163,23,255); DARK=(28,31,34,255); STEEL=(98,105,109,255)
EDGE=(164,170,170,255); BLACK=(15,18,21,255); GLASS=(66,101,116,255)
LIGHT=(250,244,208,255); RED=(180,20,16,255)
nodes=[]; rig_tracks=[]; rig_wheels=[]; rig_cylinders=[]
def v(x): return np.array(x,dtype=float)
def unit(a): return a/np.linalg.norm(a)
def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def quat_to_z(direction):
    d=unit(v(direction)); dot=float(d[2])
    if dot < -.999999: return (1,0,0,0)
    q=np.array([-d[1],d[0],0,1+dot]);return tuple(q/np.linalg.norm(q))
def node(name,at=(0,0,0),parent=-1,quat=(0,0,0,1)):
    assert len(name.encode())<=31 and all(n["name"]!=name for n in nodes)
    i=len(nodes);nodes.append(dict(name=name,parent=parent,at=v(at),quat=quat,faces=[]))
    return i
def world(i):
    n=nodes[i]; r=rotation(n["quat"]);t=n["at"]
    if n["parent"]>=0:
        pr,pt=world(n["parent"]);return pr@r,pr@t+pt
    return r,t
def local(i,p):
    r,t=world(i);return r.T@(v(p)-t)
def face(i,pts,color=YELLOW,slot=10):
    pts=[v(p) for p in pts]
    normal=sum((np.cross(a,b) for a,b in zip(pts,pts[1:]+pts[:1])),np.zeros(3))
    if np.linalg.norm(normal)<1e-10: return
    nodes[i]["faces"].append((pts,unit(normal),color,slot))
def box(i,c,size,color=YELLOW,slot=10,rot=None):
    c=v(c);h=v(size)/2
    pts=np.array([[a*h[0],b*h[1],d*h[2]] for a,b,d in
                  [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                   (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
    if rot is not None: pts=pts@rot.T
    pts+=c
    for inds in [(0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2)]:
        face(i,[pts[j] for j in inds],color,slot)
def beam(i,a,b,width,height=None,color=YELLOW):
    a,b=v(a),v(b);r=rotation(quat_to_z(b-a))
    box(i,(a+b)/2,(width,height or width,np.linalg.norm(b-a)),color,rot=r)
def cylinder(i,a,b,r,color=YELLOW,n=16,r2=None,slot=10):
    a,b=v(a),v(b);d=unit(b-a)
    u=unit(np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0)));w=np.cross(d,u)
    rings=[[c+rr*(u*math.cos(2*math.pi*j/n)+w*math.sin(2*math.pi*j/n)) for j in range(n)]
           for c,rr in [(a,r),(b,r if r2 is None else r2)]]
    face(i,list(reversed(rings[0])),color,slot);face(i,rings[1],color,slot)
    for j in range(n): face(i,[rings[0][j],rings[0][(j+1)%n],rings[1][(j+1)%n],rings[1][j]],color,slot)
def tube(i,points,r=.025,color=DARK):
    for a,b in zip(points,points[1:]): cylinder(i,a,b,r,color,10)
def prism_x(i,x0,x1,profile,color=YELLOW):
    # Convex profile in Y,Z. Check winding via normal for consistent outward faces.
    p=[(x0,y,z) for y,z in profile];q=[(x1,y,z) for y,z in profile]
    n=np.cross(v(p[1])-v(p[0]),v(p[2])-v(p[0]))
    if n[0]>0: p.reverse();q.reverse()
    face(i,p,color);face(i,list(reversed(q)),color)
    for j in range(len(p)):face(i,[p[j],q[j],q[(j+1)%len(p)],p[(j+1)%len(p)]],color)
def bolts(i,centers,axis=(0,0,1),r=.025):
    for c in centers:cylinder(i,v(c)-v(axis)*.012,v(c)+v(axis)*.012,r,EDGE,6)
FONT={"C":["111","100","100","100","111"],"A":["010","101","111","101","101"],
"T":["111","010","010","010","010"],"D":["110","101","101","101","110"],
"1":["010","110","010","010","111"]}
def side_text(i,text,x,y,z,height=.33,side=1,color=LIGHT):
    s=height/5; cur=0
    for ch in text:
        for row,line in enumerate(FONT[ch]):
            for col,k in enumerate(line):
                if k=="1":box(i,(x,y+(2-row)*s,z+side*(cur+col)*s),(.008,s*.88,s*.88),color)
        cur+=4
def curved_blade(i):
    # U profile, with forward curved wings. Overall cutting width exactly 6.340 m.
    profile=[(-1.05,.60),(-.78,.38),(-.35,.17),(.15,.03),(.75,.03),(1.25,.16),(1.65,.38)]
    xs=np.linspace(-3.17,3.17,33)
    def p(x,y,z,back=False):
        wing=.86*(abs(x)/3.17)**5
        return (x,y,z+wing-(.14 if back else 0))
    for a,b in zip(xs,xs[1:]):
        for (y,z),(yy,zz) in zip(profile,profile[1:]):
            face(i,[p(a,y,z),p(b,y,z),p(b,yy,zz),p(a,yy,zz)],YELLOW)
            face(i,[p(a,yy,zz,True),p(b,yy,zz,True),p(b,y,z,True),p(a,y,z,True)],YELLOW)
        for y,z in [profile[0],profile[-1]]:
            face(i,[p(a,y,z),p(a,y,z,True),p(b,y,z,True),p(b,y,z)],EDGE if y<0 else YELLOW)
    for x in [-3.17,3.17]:
        # Wing end cap. Width remains within blade envelope.
        a=[p(x,y,z) for y,z in profile]
        b=[p(x,y,z,True) for y,z in reversed(profile)]
        if x>0:face(i,list(reversed(a+b)),YELLOW)
        else:face(i,a+b,YELLOW)
        # Closed side plates between curved back and straight leading edge.
        inner=x-.07 if x>0 else x+.07
        for (y,z),(yy,zz) in zip(profile,profile[1:]):
            fz=1.48-(y+1.05)/2.70*.18;ffz=1.48-(yy+1.05)/2.70*.18
            outer=[(x,y,z+.86),(x,yy,zz+.86),(x,yy,ffz),(x,y,fz)]
            inward=[(inner,y,z+.86),(inner,yy,zz+.86),(inner,yy,ffz),(inner,y,fz)]
            face(i,outer if x>0 else list(reversed(outer)),YELLOW)
            face(i,list(reversed(inward)) if x>0 else inward,YELLOW)
            face(i,[(x,y,fz),(x,yy,ffz),(inner,yy,ffz),(inner,y,fz)],EDGE)
    # Cutting edge in many replaceable segments, follows wing curvature.
    for a,b in zip(xs,xs[1:]):
        za=.60+.86*(abs(a)/3.17)**5;zb=.60+.86*(abs(b)/3.17)**5
        face(i,[(a,-1.05,za+.02),(b,-1.05,zb+.02),(b,-.91,zb+.005),(a,-.91,za+.005)],EDGE)
        face(i,[(a,-1.05,za+.02),(a,-1.05,za-.16),(b,-1.05,zb-.16),(b,-1.05,zb+.02)],STEEL)
    bolts(i,[(x,-.96,.625+.86*(abs(x)/3.17)**5) for x in np.linspace(-3,3,25)])
    for x in np.linspace(-2.8,2.8,9):
        box(i,(x,.28,-.14),(.12,2.26,.24),YELLOW)
    box(i,(0,.6,-.30),(5.65,.32,.4),YELLOW)
    box(i,(0,-.55,-.25),(5.65,.22,.32),YELLOW)
def make_cylinder(name,base_parent,base_world,end_parent,end_world,length,r=.11):
    base=node(name+"_base",local(base_parent,base_world),base_parent)
    end=node(name+"_end",local(end_parent,end_world),end_parent)
    q=quat_to_z(v(end_world)-v(base_world)); dist=np.linalg.norm(v(end_world)-v(base_world))
    barrel=node(name+"_barrel",base_world,0,q)
    cylinder(barrel,(0,0,0),(0,0,length),r,YELLOW,16)
    cylinder(barrel,(0,0,length-.08),(0,0,length+.02),r*1.12,DARK,16)
    # Shaft extends back from its end pin; rig keeps the two pins connected.
    shaft=node(name+"_shaft",end_world,0,q)
    cylinder(shaft,(0,0,-max(.15,dist-length+.16)),(0,0,0),r*.57,EDGE,16)
    cylinder(shaft,(-r,0,0),(r,0,0),r*.78,YELLOW,16)
    rig_cylinders.append(dict(base=nodes[base]["name"],end=nodes[end]["name"],
                              barrel=nodes[barrel]["name"],shaft=nodes[shaft]["name"],
                              barrel_length_m=length,pin_axis=[1,0,0]))
def hull_model():
    root=node("frame")
    box(root,(0,1.08,-.05),(2.28,.56,5.45))
    box(root,(0,1.50,-.45),(2.50,.50,5.85))
    # Long engine hood, sloped transition and front radiator.
    prism_x(root,-1.12,1.12,[(1.72,.05),(1.72,2.83),(2.70,2.83),(3.00,.24)])
    box(root,(0,2.22,2.85),(2.22,1.10,.14),DARK)
    for x in np.linspace(-1.02,1.02,27):box(root,(x,2.23,2.94),(.028,1.03,.024),STEEL)
    for y in [1.73,2.70]:box(root,(0,y,2.975),(2.27,.06,.045))
    box(root,(0,2.80,2.81),(1.75,.11,.08),BLACK)
    # Hood side panels and vents, service hatches and branding panels.
    for s in [-1,1]:
        box(root,(s*1.135,2.30,1.12),(.04,.77,2.55))
        for z in np.linspace(.2,1.7,17):box(root,(s*1.162,2.41,z),(.028,.40,.038),DARK)
        box(root,(s*1.176,2.14,2.18),(.035,.36,.95),BLACK)
        side_text(root,"CAT",s*1.201,2.18,2.60 if s>0 else 1.79,.28,-s)
        # Reference-informed recessed service panel and rivet pattern.
        box(root,(s*1.195,1.96,1.18),(.025,.32,1.12),STEEL)
        for z in np.linspace(.70,1.66,8):
            cylinder(root,(s*1.214,2.14,z),(s*1.224,2.14,z),.018,EDGE,8)
        for y in [1.76,2.12,2.48]:
            box(root,(s*1.206,y,.30),(.025,.055,.055),EDGE)
            box(root,(s*1.206,y,2.02),(.025,.055,.055),EDGE)
        # Rear tank/bulkhead and access platforms.
        box(root,(s*1.02,2.24,-2.16),(.38,1.12,1.65))
        box(root,(s*1.45,2.00,-.95),(.59,.18,2.60),DARK)
        box(root,(s*1.45,1.88,-1.4),(.59,.14,2.70))
        for k in range(5):box(root,(s*(1.71+k*.025),.72+k*.27,-1.0),(.38,.09,.43),STEEL)
        tube(root,[(s*1.62,1.12,-.77),(s*1.62,2.95,-.77),(s*1.62,3.15,-1.20),
                   (s*1.62,3.15,-2.53),(s*1.62,2.05,-2.53)],.035)
        for z in [-2.5,-1.8,-1.2]:cylinder(root,(s*1.62,2.06,z),(s*1.62,3.15,z),.027,DARK,10)
        # Raised final drive frames and wheel guarding.
        beam(root,(s*1.448,.80,-2.22),(s*1.448,.80,2.22),.35,.42)
        beam(root,(s*1.448,.80,-2.0),(s*1.448,2.35,-1.62),.38,.42)
        beam(root,(s*1.448,2.35,-1.62),(s*1.448,.80,1.2),.28,.32)
        # Exhausts and precleaners.
        cylinder(root,(s*.75,2.94,.39),(s*.75,4.14,.39),.105,DARK)
        cylinder(root,(s*.75,3.62,.39),(s*.75,3.95,.39),.16,DARK)
        cylinder(root,(s*.72,2.98,1.03),(s*.72,3.62,1.03),.13,DARK)
        cylinder(root,(s*.72,3.62,1.03),(s*.72,3.71,1.03),.23,DARK)
        # Side CAT/D11 placard at rear.
        box(root,(s*1.233,2.32,-2.2),(.045,.5,1.15),BLACK)
        side_text(root,"D11",s*1.261,2.35,-1.78 if s>0 else -2.63,.36,-s)
    # Cab: closed glass volume plus structural ROPS, window frame strips.
    cab=(0,3.42,-1.08)
    box(root,cab,(1.86,1.78,1.93),GLASS,5)  # Invisible closed weather volume.
    # Native slot 5 is not visible window glass. These outward-only dark panes are slot 10.
    window=(37,50,61,255)
    front=[(-.88,2.72,-.109),(.88,2.72,-.109),(.88,4.25,-.109),(-.88,4.25,-.109)]
    rear=[(-.88,2.72,-2.055),(.88,2.72,-2.055),(.88,4.25,-2.055),(-.88,4.25,-2.055)]
    face(root,front,window);face(root,list(reversed(rear)),window)
    for side in [-1,1]:
        points=[(side*.945,2.72,-.17),(side*.945,2.72,-2.0),
                (side*.945,4.25,-2.0),(side*.945,4.25,-.17)]
        face(root,points if side>0 else list(reversed(points)),window)
    box(root,(0,2.58,-1.10),(2.14,.22,2.10))
    box(root,(0,4.39,-1.10),(2.20,.24,2.20))
    for s in [-1,1]:
        for z in [-2.07,-.10]:beam(root,(s*.96,2.60,z),(s*.96,4.35,z),.14,.14,DARK)
        box(root,(s*.969,3.0,-1.1),(.1,.07,1.89),DARK)
        box(root,(s*.969,3.65,-1.76),(.11,1.32,.08),DARK)
        box(root,(s*1.01,3.12,-.38),(.07,.1,.24),EDGE)
        # Work lights, mirrors and cab entry rails.
        for z in [-2.15,0]:
            box(root,(s*.78,4.28,z),(.30,.20,.14),DARK)
            box(root,(s*.78,4.28,z+(.08 if z==0 else -.08)),(.24,.14,.02),LIGHT,6)
        beam(root,(s*1.03,4.0,-.02),(s*1.38,4.0,.03),.035,color=DARK)
        box(root,(s*1.41,3.97,.03),(.09,.34,.23),DARK)
        box(root,(s*1.46,3.97,.03),(.012,.28,.18),EDGE)
        tube(root,[(s*1.18,2.7,-.12),(s*1.18,3.63,-.12)],.03)
    # Front and rear window muntins, grille and wiper.
    for z in [-2.085,-.105]:
        box(root,(0,3.04,z),(1.81,.065,.065),DARK)
        box(root,(0,4.23,z),(1.81,.065,.065),DARK)
    tube(root,[(.62,3.03,-.01),(.12,3.62,-.01),(-.28,3.74,-.01)],.015)
    # Interior, visible through glass and in first person.
    box(root,(0,2.73,-1.1),(1.73,.14,1.82),DARK)
    seat=node("operator_seat",(0,2.91,-1.30),root)
    box(seat,(0,.14,0),(.70,.20,.67),BLACK)
    box(seat,(0,.52,-.30),(.69,.80,.15),BLACK)
    for x in [-.45,.45]:box(seat,(x,.38,0),(.17,.13,.58),DARK)
    box(root,(0,3.03,-.24),(1.55,.28,.29),DARK)
    box(root,(0,3.24,-.31),(.36,.20,.04),BLACK)
    box(root,(0,3.24,-.282),(.28,.14,.013),(84,144,157,255))
    for s in [-1,1]:
        beam(root,(s*.49,3.23,-.90),(s*.49,3.48,-.82),.045,color=BLACK)
        cylinder(root,(s*.49,3.48,-.82),(s*.49,3.53,-.82),.07,BLACK,12)
        box(root,(s*.2,2.85,-.35),(.19,.035,.23),BLACK)
    # Beacon at sourced maximum height.
    cylinder(root,(.72,4.51,-1.50),(.72,4.723,-1.50),.095,(232,116,13,255),16,slot=6)
    box(root,(0,2.18,-2.99),(2.52,.88,.34))
    box(root,(0,2.21,-3.18),(1.90,.38,.03),BLACK)
    # Main lift frame and its pivot, mesh origin coincides with hinge.
    lift=node("lift_frame",(0,1.10,-1.80),root)
    for s in [-1,1]:
        beam(lift,(s*1.96,0,0),(s*1.96,.08,6.18),.27,.35)
        cylinder(lift,(s*1.96-.19,0,0),(s*1.96+.19,0,0),.24,DARK)
    box(lift,(0,.08,5.98),(3.96,.28,.50))
    blade=node("blade",(0,.08,6.32),lift);curved_blade(blade)
    ripper=node("ripper",(0,1.65,-3.15),root)
    for s in [-1,1]:
        beam(ripper,(s*.81,0,0),(s*.81,-.03,-1.12),.27,.33)
        cylinder(ripper,(s*.95,0,0),(s*.66,0,0),.22,DARK)
    box(ripper,(0,-.05,-1.08),(2.3,.51,.51))
    # Single shank profile, thick forged steel tooth with replaceable tip.
    prism_x(ripper,-.19,.19,[(.20,-.94),(.25,-1.36),(-.60,-1.65),(-1.36,-1.78),
                             (-1.42,-1.56),(-.65,-1.21)],STEEL)
    prism_x(ripper,-.23,.23,[(-1.42,-1.56),(-1.50,-1.85),(-1.22,-1.78),(-1.20,-1.58)],DARK)
    cylinder(ripper,(-.30,-.03,-1.16),(.30,-.03,-1.16),.16,YELLOW)
    for s,label in [(1,"left"),(-1,"right")]:
        make_cylinder("lift_"+label,root,(s*.92,2.75,2.35),blade,(s*1.55,1.55,4.35),1.25,.14)
        make_cylinder("rip_"+label,root,(s*.88,2.65,-2.87),ripper,(s*.88,1.63,-4.18),.76,.13)
    # Track path = convex hull of idler/sprocket discs, resampled at constant arc length.
    samples=[]
    for z,y,r in [(-2.222,.79,.69),(2.222,.79,.69),(-1.62,2.35,.62)]:
        for a in np.linspace(0,2*math.pi,48,endpoint=False):
            samples.append((z+r*math.cos(a),y+r*math.sin(a)))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    points=sorted(set(samples));lo=[];hi=[]
    for p in points:
        while len(lo)>1 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
        lo.append(p)
    for p in reversed(points):
        while len(hi)>1 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
        hi.append(p)
    path=lo[:-1]+hi[:-1];segments=[np.linalg.norm(v(path[(j+1)%len(path)])-v(p)) for j,p in enumerate(path)]
    length=sum(segments);pitch=length/46
    def point_at(s):
        for j,L in enumerate(segments):
            if s<=L:
                a=v(path[j]);b=v(path[(j+1)%len(path)]);q=a+(b-a)*s/L;d=unit(b-a)
                return q,d
            s-=L
        return v(path[0]),unit(v(path[1])-v(path[0]))
    for side,label in [(1,"left"),(-1,"right")]:
        x=side*1.448
        for k in range(46):
            phase=(k+.5)*pitch;(z,y),(dz,dy)=point_at(phase);angle=math.atan2(-dy,dz)
            n=node("shoe_"+label+str(k).zfill(2),(x,y,z),root,(math.sin(angle/2),0,0,math.cos(angle/2)))
            box(n,(0,0,0),(.710,.095,pitch*.93),STEEL)
            box(n,(0,-.075,0),(.710,.090,.055),EDGE)
            for xx in [-.17,.17]:
                box(n,(xx,.075,0),(.095,.12,pitch*.82),DARK)
                bolts(n,[(xx,-.05,-pitch*.25),(xx,-.05,pitch*.25)],(0,-1,0),.018)
            rig_tracks.append(dict(node=nodes[n]["name"],side=side,phase_m=phase))
        wheels=[(-2.222,.79,.63),(2.222,.79,.63),(-1.62,2.35,.56)]
        wheels += [(float(z),.50,.31) for z in np.linspace(-1.72,1.72,7)]
        for k,(z,y,r) in enumerate(wheels):
            n=node("wheel_"+label+str(k).zfill(2),(x,y,z),root)
            cylinder(n,(-.24,0,0),(.24,0,0),r,DARK,24)
            cylinder(n,(-.27,0,0),(.27,0,0),r*.81,YELLOW,24)
            cylinder(n,(side*.28,0,0),(side*.32,0,0),r*.34,STEEL,16)
            bolts(n,[(side*.332,r*.54*math.sin(a),r*.54*math.cos(a))
                     for a in np.linspace(0,2*math.pi,8,endpoint=False)],(side,0,0),min(.035,r*.09))
            if k==2:
                for a in np.linspace(0,2*math.pi,18,endpoint=False):
                    box(n,(0,r*math.sin(a),r*math.cos(a)),(.52,.11,.11),STEEL)
            rig_wheels.append(dict(node=nodes[n]["name"],side=side,radius_m=r))
    return path,length
def triangulate(pts,normal):
    # Ear clipping preserves concave blade-end and ripper cap polygons.
    drop=int(np.argmax(np.abs(normal)));xy=[np.delete(p,drop) for p in pts]
    def cross(a,b,c):return float(np.cross(b-a,c-a))
    area=sum(float(np.cross(xy[j],xy[(j+1)%len(xy)])) for j in range(len(xy)))
    sign=1 if area>0 else -1
    remaining=list(range(len(pts)));tri=[]
    while len(remaining)>3:
        found=False
        for k,b in enumerate(remaining):
            a=remaining[k-1];c=remaining[(k+1)%len(remaining)]
            if cross(xy[a],xy[b],xy[c])*sign<=1e-10:continue
            occupied=False
            for other in remaining:
                if other in (a,b,c):continue
                q=xy[other]
                if all(t>=-1e-10 for t in (cross(xy[a],xy[b],q)*sign,
                       cross(xy[b],xy[c],q)*sign,cross(xy[c],xy[a],q)*sign)):
                    occupied=True;break
            if occupied:continue
            tri.append((a,b,c));remaining.pop(k);found=True;break
        if not found:
            # Remove collinear outline points; do not emit a zero-area triangle.
            for k,b in enumerate(remaining):
                a=remaining[k-1];c=remaining[(k+1)%len(remaining)]
                if abs(cross(xy[a],xy[b],xy[c]))<1e-9:
                    remaining.pop(k);found=True;break
            if not found:raise ValueError("Non-simple polygon cannot be triangulated")
    if len(remaining)==3:
        a,b,c=remaining
        if abs(cross(xy[a],xy[b],xy[c]))>1e-10:tri.append(tuple(remaining))
    return tri

def mesh_write(path):
    verts=[];indices=[];ranges=[]
    for ni,n in enumerate(nodes):
        for slot in sorted(set(f[3] for f in n["faces"])):
            start=len(indices);base=len(verts)
            for pts,normal,color,ss in n["faces"]:
                if ss!=slot:continue
                first=len(verts)-base
                verts.extend([(*p,*normal,*color) for p in pts])
                for tri in triangulate(pts,normal):
                    a,b,c=[pts[j] for j in tri]
                    if np.dot(np.cross(b-a,c-a),normal)<=1e-12:
                        raise ValueError("Invalid generated triangle in "+n["name"])
                    indices.extend(first+j for j in tri)
            ranges.append((ni,slot,start,len(indices)-start,base))
    with path.open("wb") as f:
        f.write(struct.pack("<4sIIIII",b"DIGM",2,len(nodes),len(ranges),len(verts),len(indices)))
        for n in nodes:
            f.write(struct.pack("<32si7f",n["name"].encode(),n["parent"],*n["at"],*n["quat"]))
        for r in ranges:f.write(struct.pack("<5I",*r))
        for vert in verts:f.write(struct.pack("<3f3f4B",*vert))
        f.write(struct.pack("<%dI"%len(indices),*indices))
    return dict(nodes=len(nodes),ranges=len(ranges),vertices=len(verts),triangles=len(indices)//3,bytes=path.stat().st_size)
def rig_write(path,points,length):
    text="[path]\npoints = "+json.dumps(points)+"\nlength = "+str(length)+"\n"
    for typ,rows in [("track",rig_tracks),("wheel",rig_wheels),("cylinder",rig_cylinders)]:
        for row in rows:
            text+="\n[["+typ+"]]\n"
            for k,val in row.items():text+=k+" = "+json.dumps(val)+"\n"
    path.write_text(text,encoding="utf-8")
def audio():
    sr=48000
    for filename,rpm in [("idle.wav",600),("work.wav",1800)]:
        # Original periodic 12-cylinder four-stroke synthesis; not a Cat recording.
        t=np.arange(sr*4)/sr; f=rpm/10
        x=np.zeros(len(t))
        for h in range(1,28):x+=np.sin(2*np.pi*f*h*t+.17*h)/(h**.95)
        x=np.tanh(x*1.5)*(.6+.06*np.sin(2*np.pi*12*t))
        x+=.03*np.sin(2*np.pi*1800*t)*(.5+.5*np.sin(2*np.pi*f*t))
        save_wav(MOD/filename,x,sr)
    t=np.arange(int(sr*.65))/sr
    x=(np.sin(2*np.pi*330*t)+.7*np.sin(2*np.pi*440*t))*np.minimum(t/.02,1)*np.minimum((.65-t)/.05,1)
    save_wav(MOD/"horn.wav",x,sr)
def save_wav(path,x,sr):
    x=x/max(1,np.max(np.abs(x)))*.74
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype("<i2").tobytes())
def main():
    MOD.mkdir(parents=True,exist_ok=True)
    path,length=hull_model();stats=mesh_write(MOD/"d_eleven.mesh")
    rig_write(MOD/"d_eleven_rig.toml",path,length);audio()
    (OUT/"geometry.json").write_text(json.dumps({**stats,"track_path_m":length,"shoe_count_per_side":46,
         "blade_width_m":6.34,"model_axes":["left","up","forward"],
         "origin":"original procedural geometry, no game/third-party vehicle mesh"} ,indent=2))
    print(json.dumps(stats))
if __name__=="__main__":main()
