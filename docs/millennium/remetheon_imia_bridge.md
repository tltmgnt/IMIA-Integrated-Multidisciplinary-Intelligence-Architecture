# REMETHEON–IMIA Research Packet Bridge

## Responsibility split

- **REMETHEON-AI** performs bounded research orchestration and emits candidate packets: candidate lemma text, stated assumptions, an argument attempt, skeptic criticism, reviewer disposition, source hashes, and a traceable open-claim identifier.
- **IMIA** validates the packet contract, preserves provenance, and maps the candidate and its assumptions into a review-ready intake representation.
- **Lean/Mathlib** remains a separate formal-check environment. A packet import is not a formal proof check.
- **TECT-X / human review** governs any later change in epistemic status.

## Data flow

`REMETHEON report JSON → ingest_report() → IMIA intake bundle → human triage → reviewed formalization task → independent kernel check`

Example:

```bash
python -m imia.remetheon_bridge artifacts/agents/agentic_research_report.json \
  --output artifacts/imia/remetheon_intake.json
```

The adapter is intentionally a pure intake boundary. It does not write to the persistent proof registry. A candidate is represented with status `PROPOSED`, an assumption record with status `ACTIVE`, and formal-check status `FORMAL_CHECK_NOT_RUN`.

## Accepted source contract

The input must use REMETHEON report schema `1.0.0`, include a source SHA-256 map, and explicitly retain:

- report certification `NOT_CERTIFIED`;
- proof promotion `NONE`;
- `human_review_required = true`;
- `automatic_merge_or_claim_promotion = false`;
- packet-level proof, promotion, prize-eligibility, formal-verification, and independent-review flags all false;
- latest-iteration formal-check, falsification-execution, and expert-review flags all false;
- a traceable claim ID embedded in the candidate statement and an `UNPROVEN:` bridge status.

Malformed, mismatched, over-claimed, or incomplete reports fail closed.

## Important limitations

1. Assumptions are preserved as a single verbatim record; an expert must decompose and normalize them before formalization.
2. Reviewer and skeptic verdicts are retained as opinions, not accepted as mathematical truth.
3. Source hashes bind the report to the input source-hash map; they do not independently fetch or authenticate external documents.
4. The adapter does not reconcile Lean toolchains. REMETHEON and IMIA formal projects must remain in isolated toolchain environments until compatibility is independently tested.
5. No Millennium problem is solved, certified, or advanced by importing a candidate packet.

## Test

Run `pytest tests/test_remetheon_bridge.py`. The tests cover a valid P-versus-NP-shaped sample packet, provenance retention, track binding, and fail-closed proof-status guards.
