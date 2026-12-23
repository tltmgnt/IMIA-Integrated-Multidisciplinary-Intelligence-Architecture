# W3.10 — Autonomous Open-Ended Research Orchestration

## Objective
Connect the W3.9 open-research policy contract to an adaptive research loop that dynamically expands questions, explores competing hypotheses, designs and runs internal experiments through injected adapters, retains negative/failed outcomes, investigates contradictions, searches across domains, and queues follow-up research.

## Runtime behavior
- Every registered adapter invocation is evaluated by `evaluate_research_request` from `imia.open_research_policy` before the adapter is called.
- Exploration is not gated by epistemic support. Operational controls independently govern resource cost, registered action types and consequential effects; knowledge promotion remains a separate evidence-gated operation.
- Follow-up questions may be emitted by exploration, hypothesis generation, competing theories, experiment design/execution, contradiction investigation, cross-domain search and hypothesis revision. Only explicit question fields are queued; descriptive contradictions are retained as results rather than treated as questions.
- Duplicate and already-processed questions are suppressed, except when explicitly reopened with new-evidence metadata.
- Hypothesis generation and competing-theory formation are distinct adapter stages. Experiment design and internal experiment execution are distinct stages.
- Failed adapter executions and negative experiment outputs are retained rather than erased. Outputs must be JSON-compatible so that retained records and digests are deterministic.
- Sessions pause when a cycle limit is reached. A per-session question cap produces the explicit `LIMIT_REACHED` state; callers may extend that cap through `extend_session_limit` and resume.
- Consequential actions require request-specific approval. The approval key is `approval_id(session_id, question, action)`; a bare action name is never sufficient authorization.
- Audit events store immutable JSON snapshots before hashing, preventing later context mutation from invalidating earlier event digests. The event chain remains in-memory and is not a durable tamper-proof log.

## Adapter contract
The application may register callables under these policy action names:
`EXPLORE`, `GENERATE_HYPOTHESIS`, `FORM_COMPETING_THEORIES`, `DESIGN_EXPERIMENT`, `RUN_INTERNAL_EXPERIMENT`, `INVESTIGATE_CONTRADICTION`, `CROSS_DOMAIN_SEARCH`, and `REVISE_HYPOTHESIS`.

Each callable receives a copied context dictionary and must return a JSON-compatible result. Missing adapters are reported as `ADAPTER_UNAVAILABLE`. Invalid cost metadata is rejected before invocation. External, sensitive, irreversible, or physical-world effects must be declared in request context and require an exact request-specific approval. Adapter code itself must be sandboxed/isolated by the deployment; this module does not create a process sandbox.

## Limits
This is policy-connected orchestration, not autonomous scientific intelligence by itself. It does not provide an LLM, literature crawler, general experiment runner, external data connector, scheduler, durable database, authenticated approval service, or independent execution environment. Research outputs remain unverified. Negative results are retained as adapter outputs, not independently validated facts. Caller-supplied new-evidence references are not authenticated here. A completed cycle is not discovery, knowledge promotion, proof, or scientific truth.

## Validation
Regression coverage includes adapter invocation and expansion, missing adapters, budget enforcement, failure retention, exact approval scope, deduplication, pause/resume, new-evidence reopening, immutable audit snapshots, question-limit extension and invalid cost metadata. CI results must be confirmed on the latest PR head before this milestone is considered validated.
