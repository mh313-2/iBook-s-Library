#!/usr/bin/env python3
"""Generate/verify the catalog from independent iBook documents; never run HTML."""
import argparse, hashlib, json, re, os, tempfile
from pathlib import Path
from validate_library import validate
from validate_recursive import validate_recursive

ROOT = Path(__file__).resolve().parent
FORMAT = "com.foliostudio.ibook.document"
CATALOG = "com.foliostudio.ibook.catalog"
LIMIT = 10 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("Invalid or oversized file: " + path.name)
    raw = path.read_bytes()
    return raw, json.loads(raw)
def write(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()
    if len(data) > LIMIT:
        raise ValueError("Generated file exceeds compatibility limit")
    if path.is_symlink():
        raise ValueError("Refusing to write through symlink")
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".catalog-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
def assemble(allow_removal=False, root=ROOT):
    manifest_path = root / "manifest.json"
    _, old = read(manifest_path)
    if old.get("format") != CATALOG or type(old.get("version")) is not int or old["version"] != 1 or not isinstance(old.get("books"), list):
        raise ValueError("Invalid existing manifest")
    old_order = [entry["id"] for entry in old["books"]]
    if len(set(old_order)) != len(old_order) or any(not isinstance(i,str) or not ID.fullmatch(i) for i in old_order):
        raise ValueError("Invalid manifest IDs")
    full_path = root / "manifest-v2.json"
    if full_path.exists():
        _, prior_full = read(full_path)
        if prior_full.get("format") != CATALOG or prior_full.get("version") != 2 or not isinstance(prior_full.get("books"),list):
            raise ValueError("Invalid existing version-2 catalog")
        full_order = [e["id"] for e in prior_full["books"]]
        if len(set(full_order)) != len(full_order) or any(not isinstance(i,str) or not ID.fullmatch(i) for i in full_order):
            raise ValueError("Invalid version-2 catalog IDs")
    else:
        full_order = old_order[:]
    folder = root / "books"
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid books directory")
    docs, legacy = {}, {}
    total_bytes = 0
    global_ids = set()
    for path in sorted(folder.iterdir()):
        if path.suffix != ".ibook":
            continue
        raw, doc = read(path)
        total_bytes += len(raw)
        if total_bytes > LIMIT:
            raise ValueError("Combined documents exceed current 10 MiB catalog limit")
        if not isinstance(doc,dict) or doc.get("format") != FORMAT or type(doc.get("version")) is not int or doc["version"] not in (1,2):
            raise ValueError("Invalid document envelope: "+path.name)
        version = doc["version"]
        node = doc.get("book") if version==1 else doc.get("root")
        if not isinstance(node,dict):
            raise ValueError("Invalid document root: "+path.name)
        i = node.get("id")
        if not isinstance(i,str) or not ID.fullmatch(i) or path.name != i+".ibook" or i in docs:
            raise ValueError("Invalid or duplicate book identity: "+path.name)
        if version==1:
            validate({"schema":1,"books":[node]})
            local_ids = {i}
            for chapter in node["chapters"]:
                local_ids.add(chapter["id"])
                local_ids.update(lesson["id"] for lesson in chapter["lessons"])
            if global_ids.intersection(local_ids):
                raise ValueError("Duplicate ID across documents")
            global_ids.update(local_ids)
            legacy[i]=node
        else:
            validate_recursive(doc,global_ids)
        if len(global_ids)>3000:
            raise ValueError("Combined catalog exceeds 3,000 nodes")
        digest = hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        docs[i] = {"id":i,"title":node["title"],"path":"books/"+path.name,"gitBlobSHA":digest,"documentVersion":version}
    # A legacy document must not disappear merely because it was converted.
    upgraded = set(old_order).intersection(docs)-legacy.keys()
    if upgraded:
        raise ValueError("Legacy-to-recursive replacement is not enabled; preserve existing version-1 IDs: "+", ".join(sorted(upgraded)))
    missing = (set(old_order) | set(full_order)) - docs.keys()
    if missing and not allow_removal:
        raise ValueError("Missing existing books: "+", ".join(sorted(missing))+"; explicit --allow-removal required")
    order = [i for i in old_order if i in legacy] + sorted(legacy.keys()-set(old_order))
    full_order = [i for i in full_order if i in docs] + sorted(docs.keys()-set(full_order))
    library = {"schema":1,"books":[legacy[i] for i in order]}
    validate(library)
    manifest = {"format":CATALOG,"version":1,"books":[{k:v for k,v in docs[i].items() if k!="documentVersion"} for i in order]}
    full = {"format":CATALOG,"version":2,"books":[docs[i] for i in full_order]}
    if size_manifest(full)>1024*1024:
        raise ValueError("Version-2 manifest exceeds 1 MiB")
    return manifest, library, full, len(global_ids)

def size_manifest(value):
    return len((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check","rebuild"])
    parser.add_argument("--allow-removal", action="store_true", help="Explicitly permit removal of missing book IDs")
    args=parser.parse_args()
    manifest, library, full, count=assemble(args.allow_removal)
    targets=[(ROOT/"manifest.json",manifest),(ROOT/"library.json",library),(ROOT/"manifest-v2.json",full)]
    if args.mode=="check":
        for path, obj in targets:
            if read(path)[1]!=obj:
                raise ValueError(path.name+" is stale; run catalog.py rebuild")
    else:
        # Validate both generated payloads before touching either file.
        for path,obj in targets:
            if len((json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode())>LIMIT:
                raise ValueError(path.name+" exceeds compatibility limit")
        for path,obj in targets:
            if not path.exists() or read(path)[1]!=obj:
                write(path,obj)
    print(f"PASS: {len(full['books'])} independent books, {count} globally unique nodes, {len(manifest['books'])} legacy-compatible books, both manifests and legacy snapshot agree")
if __name__=="__main__":
    main()
