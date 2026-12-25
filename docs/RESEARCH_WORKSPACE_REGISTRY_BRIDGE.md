# Research Workspace Evidence and Claim Registry Bridge

**Status:** explicit, local registry-linking adapter.

This bridge connects a workspace evidence reference to an existing IMIA `ProofRegistry` claim and a typed `EvidenceRecord` store. It does not create claims, assess evidence, authenticate sources, or change claim status.

## Files

- Workspace JSON: retains the user-entered reference and the registry-link receipt.
- Claim registry JSON: existing `ProofRegistry.to_dict()` format; the selected claim receives the evidence ID and a provenance pointer.
- Evidence registry JSON: `imia.workspace-evidence.v1`, containing typed `EvidenceRecord` objects and their metadata/digests.

## CLI

First, create a workspace, project, and evidence reference using the commands in [PERSISTENT_RESEARCHER_WORKSPACES.md](PERSISTENT_RESEARCHER_WORKSPACES.md). Then prepare an existing claim registry JSON file using the `ProofRegistry` schema.

```bash
imia workspace link-evidence research-workspace.json PROJECT_ID EVIDENCE_ID \
  --claim-id CLAIM_ID \
  --claim-registry proof-registry.json \
  --evidence-registry workspace-evidence-registry.json
```

The command rejects unknown projects, evidence references, or claims; invalid claim registries; conflicting evidence IDs; and attempts to retarget an already linked workspace reference to a different claim.

## Link semantics

The adapter creates a typed `EvidenceRecord` with the workspace URI as its locator and records project/evidence/claim identifiers in metadata. It adds the evidence ID and a stable workspace provenance pointer to the selected `ProofRegistry` claim.

**The claim's existing status is preserved exactly.** For example, linking a reference to a `REPRODUCED` claim leaves it `REPRODUCED`; it does not re-assess or re-certify the claim. The workspace link and evidence record explicitly remain `UNASSESSED` / `unassessed`. A URI and digest preserve the declared reference and its metadata; they do not establish source authenticity, logical support, mathematical correctness, or independent reproduction.

Evidence assessment remains a separate action using IMIA's existing `EvidenceRecord` and `evidence_assessment.assess` workflow. Governed claim transitions remain under the existing TECT-X / governed-evidence workflow and its explicit reviewer and rationale requirements. This bridge never calls those transitions.

## Persistence and recovery

Each JSON file is written using a temporary file and atomic replacement. The three-file update is **not** a single filesystem transaction. If interrupted between writes, an evidence record or claim link may exist before the workspace receipt is saved. The operation is idempotent and can be retried with the same paths and IDs to complete the workspace receipt. It refuses conflicting provenance rather than silently overwriting it.

The implementation does not add concurrent-writer locking, authenticated user identity, source retrieval, evidence assessment, or multi-user synchronization.

## Validation

```bash
pytest tests/test_research_workspace_registry.py tests/test_research_workspace.py tests/test_proof_registry.py
```

Tests cover typed provenance registration, preserved claim status, idempotent retries, unknown claims, retargeting, malformed registries, and post-link evidence edits. Test definitions do not substitute for checking CI on the exact commit.
