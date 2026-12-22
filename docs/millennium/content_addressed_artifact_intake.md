# Content-addressed Millennium artifact intake

## What this adds

`imia.millennium_artifact_store` accepts a file that a researcher has already obtained, hashes its exact bytes with SHA-256, and stores it at:

```
<store>/sha256/<first-two-hex>/<full-sha256>
```

Identical content is deduplicated. Existing objects are re-hashed before reuse. The manifest records the source URL, immutable source revision supplied by the operator, media type, original filename, byte count, digest, and storage URI.

## Safety and integrity properties

- No network fetching is performed. Researchers obtain artifacts through approved channels and supply the local path.
- Only absolute HTTPS provenance URLs are accepted.
- An immutable source revision or commit is mandatory.
- Symlink source files are rejected; a configurable maximum file size is enforced.
- The stored object is checked after writing; verification re-hashes it and compares both digest and byte count.
- The storage URI is content-addressed, not a claim that the source is authoritative.

## What a successful hash does not prove

The result is explicitly labeled `BYTE_INTEGRITY_ONLY`. It does not establish authorship, authenticity, correctness, theorem-to-claim correspondence, absence of hidden assumptions, Lean kernel acceptance, or independent mathematical review. Those remain separate IMIA/TECT-X gates.

## Example

```python
from imia.millennium_artifact_store import ingest_artifact_file, verify_stored_artifact

manifest = ingest_artifact_file(
    "downloads/paper.pdf",
    "research-artifacts",
    artifact_id="bsd-paper-2026-12-19",
    kind="manuscript_pdf",
    source_url="https://github.com/openai/math/blob/<commit>/preprints/.../paper.pdf",
    source_revision="git:<full-commit-sha>",
    media_type="application/pdf",
)
check = verify_stored_artifact(manifest, store_dir="research-artifacts")
assert check["valid"]
```

Do not use a mutable `main` branch URL as the revision. Resolve it to a full commit SHA and preserve that value in the manifest.
