import zipfile,shutil,json
from pathlib import Path
out=Path("out");mod=out/"raicoon_cat_d11"
# Embedded ZIP is flat, manual ZIP has precisely one native mod folder.
with zipfile.ZipFile(out/"payload.zip","w",zipfile.ZIP_DEFLATED) as z:
    for p in sorted(mod.iterdir()):z.write(p,p.name)
with zipfile.ZipFile(out/"Cat-D11-0.1.0-Native-Mod.zip","w",zipfile.ZIP_DEFLATED) as z:
    for p in sorted(mod.iterdir()):z.write(p,"raicoon_cat_d11/"+p.name)
for f in ["README.md","SPECIFICATIONS.md","Release-Notes.md","LICENSE.txt"]:
    shutil.copyfile(Path("native/cat-d11")/f,out/f)
with zipfile.ZipFile(out/"Cat-D11-0.1.0-Source.zip","w",zipfile.ZIP_DEFLATED) as z:
    for p in sorted(Path("native/cat-d11").glob("*")):
        if p.is_file():z.write(p,"source/"+p.name)
    for name in ["Cat-D11-Raicoon.blend","Cat-D11-Raicoon.glb"]:z.write(out/name,name)
    for p in sorted(mod.iterdir()):z.write(p,"native/raicoon_cat_d11/"+p.name)
assert sum(p.stat().st_size for p in mod.iterdir())<256*1024**2
print("Native mod, source assets and installer payload packaged.")
