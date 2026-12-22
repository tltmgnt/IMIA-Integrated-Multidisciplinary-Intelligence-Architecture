# Official Clay PDF ingestion

## Source validation

The official Clay problem pages link directly to the six technical statement PDFs:

| Problem ID | PDF |
|---|---|
| `riemann-hypothesis` | https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf |
| `navier-stokes` | https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf |
| `yang-mills-mass-gap` | https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf |
| `hodge-conjecture` | https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf |
| `birch-swinnerton-dyer` | https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf |
| `p-vs-np` | https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf |

The links were opened from the official CMI problem pages and the returned resources were identified as PDFs. The browser-readable text is useful for source review, but it is not the original PDF byte stream.

## Run the byte-ingestion workflow

From the repository root, with Python and network access to `www.claymath.org`:

```bash
python scripts/ingest_millennium_official_statements.py
```

Optional paths:

```bash
python scripts/ingest_millennium_official_statements.py \
  --store artifacts/millennium \
  --manifest research/millennium/official_pdf_ingestion_manifest.json
```

The script:
1. accepts only the six hard-coded official Clay HTTPS PDF URLs;
2. rejects unexpected redirect hosts, non-PDF payloads, and files above 30 MiB;
3. computes SHA-256 from the acquired bytes;
4. passes the local file to IMIA's content-addressed artifact store;
5. immediately re-hashes each stored object;
6. writes a JSON manifest with the retrieval timestamp, URL, HTTP metadata, byte count, SHA-256, storage URI, and integrity result.

The source revision is recorded as `sha256:<digest>`, an immutable content identity. HTTP ETag and Last-Modified are retained as supplementary transport metadata, not treated as authoritative version IDs.

## Current execution status in this development environment

The official PDF resources were discoverable and readable through the web research interface. Direct binary retrieval from the execution container failed because DNS/network access to `www.claymath.org` was unavailable. Therefore **no PDF bytes have been ingested here, and no PDF SHA-256 values are claimed**.

Run the command above in a network-enabled checkout to perform actual byte ingestion. A successful run must report six artifacts and six successful post-storage integrity checks.

## What a successful ingestion does not establish

- It verifies that stored bytes match their SHA-256 manifests.
- It does not verify that a transcription is mathematically correct.
- It does not establish manuscript/Lean theorem equivalence.
- It does not validate a proof or resolve a Millennium Problem.
