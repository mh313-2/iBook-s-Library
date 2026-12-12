# iBook's Library

Public source of truth for iBook learning content.

- `books/`: independent portable .ibook files, one per stable book ID.
- `manifest.json`: ordered catalog of document paths, titles and Git blob hashes.
- `library.json`: generated schema-1 compatibility snapshot. Current clients continue reading this unchanged interface.

**Agent entry point:** read [AGENTS.md](AGENTS.md) before reading or writing library content. It defines mandatory lesson HTML, meaningful summary covers for every new or materially revised lesson, graph priority, future hierarchy principles, and the existing safe editing workflow.

Edit individual documents according to AGENTS.md, then run:

```sh
python3 catalog.py rebuild
python3 catalog.py check
python3 validate_library.py library.json
```

Commit the changed documents, manifest and compatibility snapshot together. The catalog verification workflow rejects mismatches. Never upload private notes, credentials, local paths or ordinary archive files. Finder placement is local and independent of GitHub names. Current clients still fetch the aggregate; incremental per-book clients and live local-file synchronization are future migration stages.
