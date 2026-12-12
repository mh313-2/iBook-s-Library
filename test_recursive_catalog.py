#!/usr/bin/env python3
"""Isolated test fixtures. Never modify real learning content."""
import copy, json, tempfile, unittest
from pathlib import Path
from catalog import assemble, CATALOG, FORMAT
from validate_recursive import validate_recursive

def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8")

def leaf(ident="leaf"):
    return {"id":ident,"title":"Core result","kind":"document","html":"<p>Result</p>",
            "preview":{"kind":"summary-cover","mode":"equation","summary":"A relationship","keyEquation":"x = y"}}

class TestCatalog(unittest.TestCase):
    def test_recursive_validation(self):
        node=leaf()
        for i in range(12):
            node={"id":f"folder-{i}","title":f"Folder {i}","kind":"container","view":{"kind":"graph"},"children":[node]}
        envelope={"format":FORMAT,"version":2,"root":node}
        self.assertEqual(validate_recursive(envelope),13)
        self.assertEqual(validate_recursive({"format":FORMAT,"version":2,"root":leaf()}),1)
        for modify in (
            lambda n:n.pop("preview"),
            lambda n:n.update(children=[]),
            lambda n:n.update(view={"kind":"graph"}),
            lambda n:n.update(preview={"kind":"summary-cover","mode":"plot","summary":"Invalid","plot":{"xLabel":"x","yLabel":"y","points":[[0,0],[0,1]]}}),
        ):
            n=leaf();modify(n)
            with self.assertRaises(ValueError):
                validate_recursive({"format":FORMAT,"version":2,"root":n})
    def test_mixed_catalog(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/"books").mkdir()
            legacy={"id":"old","title":"Old","chapters":[{"id":"chapter","title":"Chapter","lessons":[{"id":"old-leaf","title":"Lesson","html":"<p>Old</p>"}]}]}
            write(root/"books/old.ibook",{"format":FORMAT,"version":1,"book":legacy})
            write(root/"manifest.json",{"format":CATALOG,"version":1,"books":[{"id":"old"}]})
            new={"format":FORMAT,"version":2,"root":{"id":"new","title":"New","kind":"container","children":[leaf()]}}
            write(root/"books/new.ibook",new)
            m,lib,full,count=assemble(root=root)
            self.assertEqual(lib,{"schema":1,"books":[legacy]})
            self.assertEqual([x["id"] for x in m["books"]],["old"])
            self.assertEqual([x["documentVersion"] for x in full["books"]],[1,2])
            self.assertEqual(count,5)
            write(root/"manifest-v2.json",full)
            duplicate=copy.deepcopy(new);duplicate["root"]["children"][0]["id"]="old-leaf"
            write(root/"books/new.ibook",duplicate)
            with self.assertRaises(ValueError):assemble(root=root)
            write(root/"books/new.ibook",new)
            write(root/"books/old.ibook",{"format":FORMAT,"version":2,"root":leaf("old")})
            with self.assertRaises(ValueError):assemble(root=root)
            write(root/"books/old.ibook",{"format":FORMAT,"version":1,"book":legacy})
            (root/"books/new.ibook").unlink()
            with self.assertRaises(ValueError):assemble(root=root)
            self.assertEqual(len(assemble(allow_removal=True,root=root)[2]["books"]),1)

if __name__=="__main__":
    unittest.main()
