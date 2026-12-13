#!/usr/bin/env python3
"""Publish a previously validated hosted build, with pinned run/artifact digests."""
import os,subprocess,json,hashlib,zipfile,io,time,urllib.request
from pathlib import Path
REPO=os.environ["GITHUB_REPOSITORY"]
RUN=int(os.environ["D11_BUILD_RUN"])
EXPECTED_HEAD=os.environ["D11_BUILD_SHA"]
EXPECTED_DIGEST=os.environ["D11_ARTIFACT_DIGEST"]
MODEL_RUN=49159355554
MODEL_SHA="6026c6f9c1675b8b4566dc3a80476080f2907a08"
EXPECTED_MAIN="6c896e3ffaa97aaa332fd9193eb2a7d7c8743d8e"
TAG="cat-d11-v0.1.0"
def api(path,method="GET",body=None):
    cmd=["gh","api",path]
    if method!="GET":cmd+=["--method",method]
    if body is not None:cmd+=["--input","-"]
    r=subprocess.run(cmd,input=json.dumps(body) if body is not None else None,capture_output=True,text=True,check=True)
    return json.loads(r.stdout) if r.stdout.strip() else None
def digest(b):return hashlib.sha256(b).hexdigest()
run=api(f"repos/{REPO}/actions/runs/{RUN}")
assert run["head_sha"]==EXPECTED_HEAD and run["conclusion"]=="success" and run["event"]=="push"
model_run=api(f"repos/{REPO}/actions/runs/{MODEL_RUN}")
assert model_run["head_sha"]==MODEL_SHA
model_jobs=api(f"repos/{REPO}/actions/runs/{MODEL_RUN}/jobs?per_page=100")["jobs"]
assert any(j["name"]=="model" and j["conclusion"]=="success" for j in model_jobs)
arts=api(f"repos/{REPO}/actions/runs/{RUN}/artifacts")["artifacts"]
art=next(a for a in arts if a["name"]=="cat-d11-ready" and not a["expired"])
assert art["digest"]==EXPECTED_DIGEST
r=subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{art['id']}/zip"],capture_output=True,check=True)
assert "sha256:"+digest(r.stdout)==EXPECTED_DIGEST
with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
    expected={"Cat-D11-0.1.0-Setup.exe","Cat-D11-0.1.0-Native-Mod.zip","Cat-D11-0.1.0-Source.zip",
        "Cat-D11-Front.png","Cat-D11-Rear.png","Cat-D11-Installer.png","README.md","SPECIFICATIONS.md",
        "Release-Notes.md","LICENSE.txt","validation.json","installer-tests.txt","SHA256SUMS.txt"}
    assert set(z.namelist())==expected and len(z.namelist())==len(expected)
    files={n:z.read(n) for n in expected}
checksum_lines=files["SHA256SUMS.txt"].decode("utf-8-sig").splitlines()
assert {line.split("  ",1)[1] for line in checksum_lines}==expected-{"SHA256SUMS.txt"}
for line in checksum_lines:
    sha,name=line.split("  ",1);assert name in expected and digest(files[name])==sha
assert files["Cat-D11-0.1.0-Setup.exe"][:2]==b"MZ"
v=json.loads(files["validation.json"]);assert v["status"]=="offline_checks_passed" and v["in_game_test"]=="NOT_RUN"
tests=files["installer-tests.txt"].decode("utf-8-sig")
assert "production GUI binary self-test" in tests and "FAIL" not in tests
with zipfile.ZipFile(io.BytesIO(files["Cat-D11-0.1.0-Native-Mod.zip"])) as z:
    assert all(n.startswith("raicoon_cat_d11/") and n.count("/")==1 for n in z.namelist())
    for name,h in v["files"].items():assert digest(z.read("raicoon_cat_d11/"+name))==h
source={}
with zipfile.ZipFile(io.BytesIO(files["Cat-D11-0.1.0-Source.zip"])) as z:
    for n in z.namelist():
        if n.startswith("source/") and n.count("/")==1:
            source["native/cat-d11/"+n.split("/",1)[1]]=z.read(n).decode("utf-8")
assert {"native/cat-d11/generate.py","native/cat-d11/Installer.cs","native/cat-d11/d_eleven.toml"}<=set(source)
main=api(f"repos/{REPO}/git/ref/heads/main")["object"]["sha"]
assert main==EXPECTED_MAIN,"Main changed; review before publishing."
base=api(f"repos/{REPO}/git/commits/{main}")["tree"]["sha"]
readme=api(f"repos/{REPO}/contents/README.md?ref={main}")
import base64
old=base64.b64decode(readme["content"]).decode("utf-8")
intro=("# Dirt Town vehicle mods\n\n"
"## New: Cat D11 U native vehicle\n\n"
"An additional D11-inspired crawler with its own original model, 634 kW engine, 106,824 kg mass, "
"6.34 m U blade, high-drive tracks and rear ripper. **Test release: offline checks passed; in-game testing pending.**\n\n"
"[Download D11 installer](https://github.com/"+REPO+"/releases/download/"+TAG+"/Cat-D11-0.1.0-Setup.exe) "
"· [D11 release and native ZIP](https://github.com/"+REPO+"/releases/tag/"+TAG+") "
"· [D11 details](native/cat-d11/README.md)\n\n"
"Installs one additive native mod folder. No stock archives or global controls are changed. "
"No Workshop upload has been made.\n\n---\n\n")
source["README.md"]=intro+old.replace("# Dirt Town — Bulldozer Only","## Existing bulldozer-only archive patch (1.4.2)",1)
for name in ["validation.json","installer-tests.txt","SHA256SUMS.txt","Release-Notes.md","SPECIFICATIONS.md"]:
    source["releases/"+TAG+"/"+name]=files[name].decode("utf-8-sig")
receipt=dict(build_run=RUN,build_sha=EXPECTED_HEAD,model_build_run=MODEL_RUN,model_build_sha=MODEL_SHA,artifact_digest=EXPECTED_DIGEST,
             offline_checked=True,in_game_tested=False,workshop_uploaded=False,
             installer_sha256=digest(files["Cat-D11-0.1.0-Setup.exe"]),native_zip_sha256=digest(files["Cat-D11-0.1.0-Native-Mod.zip"]))
source["releases/"+TAG+"/build-receipt.json"]=json.dumps(receipt,indent=2)+"\n"
tree=api(f"repos/{REPO}/git/trees","POST",dict(base_tree=base,tree=[dict(path=p,mode="100644",type="blob",content=c) for p,c in source.items()]))
commit=api(f"repos/{REPO}/git/commits","POST",dict(message="Add original native Cat D11 U test release and offline validation",tree=tree["sha"],parents=[main]))
# Fast-forward only; no force and no changes to legacy package source.
api(f"repos/{REPO}/git/refs/heads/main","PATCH",dict(sha=commit["sha"],force=False))
dist=Path("release");dist.mkdir()
for name,data in files.items():(dist/name).write_bytes(data)
subprocess.run(["gh","release","create",TAG,"--repo",REPO,"--target",commit["sha"],
    "--title","Cat D11 U 0.1.0 - Native Vehicle Test Release","--notes-file",str(dist/"Release-Notes.md"),
    "--prerelease","--latest=false","--draft"],check=True)
subprocess.run(["gh","release","upload",TAG,"--repo",REPO]+[str(dist/n) for n in sorted(files)],check=True)
subprocess.run(["gh","release","edit",TAG,"--repo",REPO,"--draft=false","--prerelease","--latest=false"],check=True)
# Verify a real public release download, not a transient workflow-artifact link.
url=f"https://github.com/{REPO}/releases/download/{TAG}/Cat-D11-0.1.0-Setup.exe"
download=None
for attempt in range(5):
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"D11-build-verification"})
        with urllib.request.urlopen(req,timeout=60) as response:download=response.read()
        break
    except Exception:
        if attempt==4:raise
        time.sleep(3)
assert download==files["Cat-D11-0.1.0-Setup.exe"]
print(json.dumps(dict(receipt,release=f"https://github.com/{REPO}/releases/tag/{TAG}",public_download_verified=True),indent=2))
