#!/usr/bin/env python3
"""Validate recursive iBook documents and structured covers without executing HTML."""
import json, math, re

LIMIT = 10 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")

def size(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))

def text(value, limit):
    return isinstance(value, str) and bool(value.strip()) and len(value.encode("utf-16-le")) // 2 <= limit

def strings(value, minimum, maximum, limit):
    return isinstance(value, list) and minimum <= len(value) <= maximum and all(text(x, limit) for x in value)

def validate_cover(p):
    if not isinstance(p, dict) or p.get("kind") != "summary-cover" or not text(p.get("summary"), 1200) or size(p) > 16384:
        raise ValueError("Missing or invalid meaningful summary cover")
    fields = {"equation":"keyEquation", "plot":"plot", "table":"table", "diagram":"steps", "key-points":"keyPoints"}
    if set(p) - {"kind", "mode", "summary", *fields.values()}:
        raise ValueError("Unsupported cover field; use data-only structured previews")
    def valid_plot(v):
        if not isinstance(v, dict) or set(v) != {"xLabel", "yLabel", "points"} or not text(v["xLabel"],60) or not text(v["yLabel"],60):
            return False
        pts = v["points"]
        return (isinstance(pts,list) and 2 <= len(pts) <= 200
                and all(isinstance(pair,list) and len(pair)==2 and all(type(n) in (int,float) and abs(n)<=1e12 and math.isfinite(n) for n in pair) for pair in pts)
                and len({pair[0] for pair in pts})>=2)
    def valid_table(v):
        return (isinstance(v,dict) and set(v)=={"columns","rows"} and strings(v["columns"],2,5,80)
                and isinstance(v["rows"],list) and 1<=len(v["rows"])<=8
                and all(strings(row,len(v["columns"]),len(v["columns"]),160) for row in v["rows"]))
    checks = {
        "keyEquation": lambda v: text(v,600),
        "plot": valid_plot,
        "table": valid_table,
        "steps": lambda v: strings(v,2,6,180),
        "keyPoints": lambda v: strings(v,1,6,240)
    }
    present = {key for key in checks if key in p}
    if not present or any(not checks[key](p[key]) for key in present):
        raise ValueError("Invalid cover content")
    mode = p.get("mode")
    if mode != "mixed" and (mode not in fields or present != {fields[mode]}):
        raise ValueError("Cover content does not match mode")
    return p

def validate_recursive(envelope, ids=None):
    if not isinstance(envelope,dict) or envelope.get("format") != "com.foliostudio.ibook.document" or type(envelope.get("version")) is not int or envelope["version"] != 2 or not isinstance(envelope.get("root"),dict) or "book" in envelope:
        raise ValueError("Expected recursive version-2 document")
    if size(envelope) > LIMIT:
        raise ValueError("Recursive document too large")
    ids = set() if ids is None else ids
    count = 0
    def visit(node, depth):
        nonlocal count
        if not isinstance(node,dict) or depth>128:
            raise ValueError("Invalid recursive node or depth exceeds 128")
        ident=node.get("id")
        if not isinstance(ident,str) or not ID.fullmatch(ident) or ident in ids or len(ids)>=3000 or not text(node.get("title"),160):
            raise ValueError("Invalid or duplicate ID/title, or too many nodes")
        ids.add(ident)
        count += 1
        view=node.get("view")
        if "view" in node and (not isinstance(view,dict) or view.get("kind") not in ("graph","cards")):
            raise ValueError("Invalid node view")
        if "preview" in node:
            validate_cover(node["preview"])
        if node.get("kind")=="container":
            if "html" in node or "chapters" in node or "lessons" in node or not isinstance(node.get("children"),list):
                raise ValueError("Container requires children, not HTML or legacy arrays")
            for child in node["children"]:
                visit(child,depth+1)
        elif node.get("kind")=="document":
            html=node.get("html")
            if "children" in node or "chapters" in node or "lessons" in node or not isinstance(html,str) or not html.strip() or len(html.encode("utf-8"))>512*1024 or (view and view.get("kind")=="graph"):
                raise ValueError("Invalid final HTML document")
            validate_cover(node.get("preview"))
        else:
            raise ValueError("Unknown recursive kind")
    visit(envelope["root"],0)
    return count
