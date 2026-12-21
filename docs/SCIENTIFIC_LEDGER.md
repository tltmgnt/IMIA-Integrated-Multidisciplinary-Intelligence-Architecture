# IMIA 1.5: scientific ledger

The ledger packages a completed run, evidence records (including provenance and source version), explicit reviews, reported reproductions and the resulting TECT-X event history into a versioned JSON bundle.

```python
from imia.agent_runtime import MockProvider, run_research
from imia.scientific_ledger import build_bundle, save_bundle, load_bundle

run = run_research(MockProvider(), "What is the proposed relationship?")
bundle, controller = build_bundle("run-001", run, (), (), "agent")
save_bundle("run-001.json", bundle)
loaded, replayed = load_bundle("run-001.json")
assert replayed.history() == controller.history()
```

Use `claim_key(run_id, index)` for a run-qualified external reference. Local controller claim IDs remain proposal-N within each bundle. The caller must assign unique run IDs and manage cross-run storage. Evidence IDs and reproduction IDs are scoped to the bundle.

Replay reconstructs the controller from the recorded inputs and compares the resulting event history. It detects inconsistent history, not deliberate coordinated changes to both inputs and history. It is not a cryptographic signature, proof of authenticity, or independent scientific verification. Files are single-writer JSON; no transactional durability or concurrency guarantees. A reported reproduction is not independently performed by this software. Source bytes and full experiment artifacts must be retained separately.

Run `python -m pytest` after installing the project and test dependencies. Tests cover round-trip replay, scoped references, invalid evidence, duplicate reproduction IDs and inconsistent history. No performance or scientific accuracy claims are made.
