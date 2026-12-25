# Reserved curriculum staging verification

Existing tests ran without the reserved corpus. The new files were checked only for source metadata, checksums and manifest separation.

```text
$ python --version
Python 3.11.18
$ python -m pytest -q
..........................................................               [100%]
58 passed in 4.24s
Reserved manifest and split integrity (metadata only)
Six original-page references and SHA-256 digests verified.
Current manifests match HEAD and contain no reserved documents.
No reserved document identifiers in existing development or regression files.
No retrieval inspection run on reserved sources.
```
