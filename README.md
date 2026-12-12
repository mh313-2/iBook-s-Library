# iBook's Library

Public source of truth for iBook learning content.

- `books/`: independent portable .ibook files, one per stable book ID.
- `manifest.json`: ordered legacy catalog of version-1 document paths, titles and Git blob hashes.
- `manifest-v2.json`: mixed-version catalog foundation, with explicit document versions. Existing clients continue using the legacy catalog.
- `library.json`: generated schema-1 compatibility snapshot. Current clients continue reading this unchanged interface.

**Agent entry point:** read [AGENTS.md](AGENTS.md) before reading or writing library content. It defines mandatory lesson HTML, meaningful summary covers for every new or materially revised lesson, graph priority, future hierarchy principles, and the existing safe editing workflow.

Edit individual documents according to AGENTS.md, then run:

```sh
python3 catalog.py rebuild
python3 catalog.py check
python3 validate_library.py library.json
```

Commit changed documents, both manifests and the compatibility snapshot together. The catalog verification workflow rejects mismatches. Never upload private notes, credentials, local paths or ordinary archive files. Finder placement is local and independent of GitHub names. Current clients still fetch the aggregate; incremental per-book clients and live local-file synchronization are future migration stages.

The recursive format validator and mixed-version catalog are staged for Mac integration. Existing books are not migrated. Shared version-2 publication remains gated on verified client support; the generator rejects replacing existing version-1 books with version-2 files. Run `python3 test_recursive_catalog.py` for isolated compatibility and recursive structure tests.
