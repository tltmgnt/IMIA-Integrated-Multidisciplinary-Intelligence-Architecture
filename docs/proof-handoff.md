# Independent proof review handoff

`imia.proof_handoff.build_handoff` takes the readiness gate inputs plus a nonempty candidate proof and optional review questions. It builds a deterministic JSON-compatible package only when the gate returns READY_FOR_INDEPENDENT_REVIEW. It includes statements, source fingerprint, readiness report, evidence, review instructions and questions.

`verify_package` recomputes the SHA-256 digest of the canonical JSON payload. This detects changes relative to the supplied digest; it does not authenticate the author, validate provenance or establish mathematical truth. A party can recompute the digest after changing the payload. Store the digest independently if integrity matters.

The proof text is supplied by the caller and is not checked by the gate. The reviewer must independently check the exact statement, assumptions, proof and relevance of evidence. A package is not a proof certificate and does not change obligation states. Review questions are optional; an empty list does not mean no gaps exist.

Run the standard unit test workflow.
