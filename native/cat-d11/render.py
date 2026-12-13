#!/usr/bin/env python3
"""Render and export the actual DIGM2 payload on the hosted runner."""
import bpy, struct, math, json, base64
from pathlib import Path
from mathutils import Vector,Quaternion
OUT=Path("out");MOD=OUT/"raicoon_cat_d11";data=(MOD/"d_eleven.mesh").read_bytes()
magic,version,nn,nr,nv,ni=struct.unpack_from("<4sIIIII",data);assert magic==b"DIGM" and version==2
p=24;nodes=[]
for i in range(nn):
    name,parent,*values=struct.unpack_from("<32si7f",data,p);p+=64
    nodes.append(dict(name=name.split(b"\0")[0].decode(),parent=parent,t=values[:3],q=values[3:]))
ranges=[struct.unpack_from("<5I",data,p+i*20) for i in range(nr)];p+=nr*20
verts=[struct.unpack_from("<3f3f4B",data,p+i*28) for i in range(nv)];p+=nv*28
indices=struct.unpack_from("<%dI"%ni,data,p)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def convert(v):return (v[0],-v[2],v[1])
materials={}
def mat(color,slot):
    key=(tuple(color),slot)
    if key in materials:return materials[key]
    m=bpy.data.materials.new("slot%d_%02x%02x%02x"%(slot,*color[:3]));m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF")
    rgb=[((c/255+.055)/1.055)**2.4 if c/255>.04045 else c/255/12.92 for c in color[:3]]
    b.inputs["Base Color"].default_value=(*rgb,1)
    b.inputs["Roughness"].default_value=.38 if slot!=5 else .16
    b.inputs["Metallic"].default_value=.35 if color[0] in range(90,180) else .08
    if slot==5:
        # Weather volume is invisible in the native game.
        b.inputs["Alpha"].default_value=0
        b.inputs["Transmission Weight"].default_value=1
        m.surface_render_method="DITHERED"
    if tuple(color[:3])==(37,50,61):
        b.inputs["Roughness"].default_value=.17
        b.inputs["Metallic"].default_value=.30
        # The game culls outward-only window faces so the cab remains visible from inside.
        geo=m.node_tree.nodes.new("ShaderNodeNewGeometry")
        clear=m.node_tree.nodes.new("ShaderNodeBsdfTransparent")
        mix=m.node_tree.nodes.new("ShaderNodeMixShader")
        output=m.node_tree.nodes.get("Material Output")
        m.node_tree.links.new(geo.outputs["Backfacing"],mix.inputs[0])
        m.node_tree.links.new(b.outputs["BSDF"],mix.inputs[1])
        m.node_tree.links.new(clear.outputs[0],mix.inputs[2])
        m.node_tree.links.new(mix.outputs[0],output.inputs["Surface"])
        m.use_backface_culling=True
    if slot==6:
        b.inputs["Emission Color"].default_value=(*rgb,1);b.inputs["Emission Strength"].default_value=.35
    materials[key]=m;return m
objects=[]
for k,n in enumerate(nodes):
    vv=[];ff=[];mi=[];mats=[]
    for node_idx,slot,first,count,base in ranges:
        if node_idx!=k:continue
        mapping={}
        for j in range(first,first+count,3):
            tri=[]
            for idx in indices[j:j+3]:
                vi=idx+base
                if vi not in mapping:
                    mapping[vi]=len(vv);vv.append(convert(verts[vi][:3]))
                tri.append(mapping[vi])
            ff.append(tri)
            material=mat(verts[indices[j]+base][6:10],slot)
            if material not in mats:mats.append(material)
            mi.append(mats.index(material))
    mesh=bpy.data.meshes.new(n["name"]);mesh.from_pydata(vv,[],ff);mesh.update()
    obj=bpy.data.objects.new(n["name"],mesh);bpy.context.collection.objects.link(obj)
    for m in mats:mesh.materials.append(m)
    for poly,ind in zip(mesh.polygons,mi):poly.material_index=ind
    if n["parent"]>=0:obj.parent=objects[n["parent"]]
    obj.location=convert(n["t"])
    x,y,z,w=n["q"];obj.rotation_mode="QUATERNION";obj.rotation_quaternion=Quaternion((w,x,-z,y))
    objects.append(obj)
for ob in bpy.context.selected_objects:ob.select_set(False)
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.export_scene.gltf(filepath=str((OUT/"Cat-D11-Raicoon.glb").resolve()),export_format="GLB",
    use_selection=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str((OUT/"Cat-D11-Raicoon.blend").resolve()))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.055));ground=bpy.context.object
g=bpy.data.materials.new("studio_ground");g.diffuse_color=(.075,.095,.105,1);ground.data.materials.append(g)
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.world.color=(.24,.24,.24)
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
def area(name,loc,energy,size):
    bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.name=name;l.data.energy=energy;l.data.shape="DISK";l.data.size=size
    l.rotation_euler=(Vector((0,0,1.8))-l.location).to_track_quat("-Z","Y").to_euler()
area("Key",(6,-6,12),3500,7);area("Fill",(-7,-3,7),2300,7);area("Rim",(2,7,10),3800,6)
bpy.ops.object.camera_add(location=(11,-15,8.0));camera=bpy.context.object;scene.camera=camera
camera.data.type="ORTHO";camera.data.ortho_scale=15.0
def view(loc,target,path,w,h):
    camera.location=loc;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(path.resolve())
    bpy.ops.render.render(write_still=True)
view((11,-15,8),(0,-.2,1.75),OUT/"Cat-D11-Front.png",1280,960)
view((-11,14,7.5),(0,.2,1.7),OUT/"Cat-D11-Rear.png",1280,960)
from PIL import Image,ImageDraw,ImageFont
im=Image.open(OUT/"Cat-D11-Front.png").convert("RGB");im.resize((640,480),Image.Resampling.LANCZOS).save(MOD/"d_eleven.jpg",quality=90,progressive=False)
for name in ["Front","Rear"]:
    im=Image.open(OUT/("Cat-D11-"+name+".png")).convert("RGB").resize((960,720),Image.Resampling.LANCZOS)
    d=ImageDraw.Draw(im);d.rectangle((0,665,960,720),fill=(15,20,24))
    try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",19)
    except OSError:font=ImageFont.load_default()
    d.text((24,675),"D11 | Modellstand 0.1 | Ingame-Test noch offen",fill="white",font=font)
    path=OUT/("Progress-"+name+".jpg");im.save(path,quality=83)
    (OUT/("preview-"+name.lower()+".json")).write_text(json.dumps({"mime":"image/jpeg","base64":base64.b64encode(path.read_bytes()).decode()}))
print("Rendered the native payload; exported original .blend and .glb.")
