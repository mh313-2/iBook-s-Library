#!/usr/bin/env python3
"""Generate/verify the catalog from independent iBook documents; never run HTML."""
import argparse, hashlib, json, re, os, tempfile
from pathlib import Path
from validate_library import validate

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
def assemble(allow_removal=False):
    manifest_path = ROOT / "manifest.json"
    _, old = read(manifest_path)
    if old.get("format") != CATALOG or type(old.get("version")) is not int or old["version"] != 1 or not isinstance(old.get("books"), list):
        raise ValueError("Invalid existing manifest")
    old_order = [entry["id"] for entry in old["books"]]
    if len(set(old_order)) != len(old_order) or any(not isinstance(i,str) or not ID.fullmatch(i) for i in old_order):
        raise ValueError("Invalid manifest IDs")
    folder = ROOT / "books"
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid books directory")
    docs = {}
    for path in sorted(folder.iterdir()):
        if path.suffix != ".ibook":
            continue
        raw, doc = read(path)
        if doc.get("format") != FORMAT or type(doc.get("version")) is not int or doc["version"] != 1:
            raise ValueError("Invalid document envelope: "+path.name)
        book = doc["book"]
        i = book["id"]
        if not isinstance(i,str) or not ID.fullmatch(i) or path.name != i+".ibook" or i in docs:
            raise ValueError("Invalid or duplicate book identity: "+path.name)
        validate({"schema":1,"books":[book]})
        digest = hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        docs[i] = (book, {"id":i,"title":book["title"],"path":"books/"+path.name,"gitBlobSHA":digest})
    missing = set(old_order) - docs.keys()
    if missing and not allow_removal:
        raise ValueError("Missing existing books: "+", ".join(sorted(missing))+"; explicit --allow-removal required")
    order = [i for i in old_order if i in docs] + sorted(docs.keys()-set(old_order))
    library = {"schema":1,"books":[docs[i][0] for i in order]}
    count = validate(library)
    manifest = {"format":CATALOG,"version":1,"books":[docs[i][1] for i in order]}
    return manifest, library, count

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check","rebuild"])
    parser.add_argument("--allow-removal", action="store_true", help="Explicitly permit removal of missing book IDs")
    args=parser.parse_args()
    manifest, library, count=assemble(args.allow_removal)
    targets=[(ROOT/"manifest.json",manifest),(ROOT/"library.json",library)]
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
    print(f"PASS: {len(manifest['books'])} independent books, {count} unique items, matching manifest and legacy snapshot")
if __name__=="__main__":
    main()
