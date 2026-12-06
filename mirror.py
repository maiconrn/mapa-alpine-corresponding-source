import concurrent.futures, hashlib, json, pathlib, shutil, urllib.request, zipfile
root=pathlib.Path("release"); root.mkdir(exist_ok=True)
data=json.loads(pathlib.Path("source-manifest.json").read_text())
def fetch(url,dest,checksum=None):
    for attempt in range(3):
        try:
            h=hashlib.sha512() if checksum and len(checksum)==128 else hashlib.sha256()
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Alpine-source-mirror"}),timeout=90) as r,dest.open("wb") as w:
                while chunk:=r.read(1024*1024):h.update(chunk);w.write(chunk)
            if checksum and h.hexdigest()!=checksum:raise ValueError("checksum mismatch")
            return
        except Exception:
            dest.unlink(missing_ok=True)
            if attempt==2:raise
def mirror(g):
    name=g["origin"]+"-"+g["commit"][:12]
    d=root/name;d.mkdir(exist_ok=True)
    fetch(g["recipe"],d/"APKBUILD")
    (d/"manifest.json").write_text(json.dumps(g,indent=2))
    for f in g["files"]:
        if not f.get("available"):
            if g["origin"]=="linux-firmware" and g["packages"]==["linux-firmware-none"]:continue
            raise RuntimeError(str(f))
        fetch(f["url"],d/pathlib.Path(f["name"]).name,f["checksum"])
    z=root/(name+".zip")
    with zipfile.ZipFile(z,"w",zipfile.ZIP_STORED,allowZip64=True) as archive:
        for p in sorted(d.iterdir()):archive.write(p,p.name)
    shutil.rmtree(d)
    print(name,z.stat().st_size,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:list(ex.map(mirror,data))
with (root/"SHA256SUMS").open("w") as out:
    for p in sorted(root.glob("*.zip")):
        with p.open("rb") as f: h=hashlib.file_digest(f,"sha256").hexdigest()
        out.write(h+"  "+p.name+"\n")
