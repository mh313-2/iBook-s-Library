#!/usr/bin/env python3
"""Validate the iBook schema without executing lesson HTML."""
import json, re, sys
from pathlib import Path

MAX_BYTES = 10 * 1024 * 1024
def validate(x):
    if not isinstance(x, dict) or type(x.get("schema")) is not int or x["schema"] != 1:
        raise ValueError("Expected library schema 1")
    ids = set()
    def items(parent, key):
        value = parent.get(key)
        if not isinstance(value, list):
            raise ValueError("Invalid " + key + " array")
        return value
    def item(node):
        if not isinstance(node, dict):
            raise ValueError("Invalid item")
        i, t = node.get("id"), node.get("title")
        if not isinstance(i, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", i) or i in ids:
            raise ValueError("Invalid or duplicate ID")
        ids.add(i)
        if len(ids) > 3000:
            raise ValueError("Too many items")
        if not isinstance(t, str) or not t.strip() or len(t.encode("utf-16-le")) // 2 > 160:
            raise ValueError("Invalid title")
    for b in items(x, "books"):
        item(b)
        for c in items(b, "chapters"):
            item(c)
            for l in items(c, "lessons"):
                item(l)
                if not isinstance(l.get("html"), str) or len(l["html"].encode("utf-8")) > 512 * 1024:
                    raise ValueError("Invalid or oversized HTML")
    if len(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode()) > MAX_BYTES:
        raise ValueError("Library too large")
    return len(ids)

if __name__ == "__main__":
    try:
        raw = Path(sys.argv[1] if len(sys.argv) > 1 else "library.json").read_bytes()
        if len(raw) > MAX_BYTES:
            raise ValueError("File too large")
        print(f"Valid library: {validate(json.loads(raw))} items")
    except Exception as exc:
        print(f"Invalid library: {exc}", file=sys.stderr)
        sys.exit(1)
