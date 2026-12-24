# M74 — Claim-Scoped AI-System Audit Gate

## Purpose

M74 adds a signed, claim-scoped audit packet contract for AI systems. It combines mathematical/formal assurance for precisely stated properties with empirical testing, adversarial evaluation, system-boundary documentation, governance review, and explicit residual-risk reporting.

The design is informed by the public discussion attributed to mathematician Jacob Zimmerman on formal methods and formal verification for AI safety: encode narrow properties that can be checked, make assumptions and system boundaries explicit, and do not infer broad safety from a local proof. It is not represented as a method authored, endorsed, or certified by Zimmerman, nor as an official Zimmerman audit standard.

## Audit layers

An audit may include any combination of:

- GOVERNANCE: accountability, authority, policies, risk ownership, incident response, deployment gates, and post-audit actions.
- MODEL: model identity/version, training/evaluation evidence, capabilities, limitations, robustness, and model-specific properties.
- APPLICATION: the deployed system around the model, including prompts, orchestration, tools, retrieval, memory, interfaces, human review, and operational environment.

The audit must explicitly inventory system components, interfaces, tools, data sources, and memory state. An omitted subsystem cannot silently inherit a guarantee established for another component.

## Claim-scoped assurance

Each claim must state:

1. A unique claim identifier and a falsifiable property.
2. A formal specification, or a precise operational criterion.
3. The exact system boundary and version.
4. Assumptions and operating conditions.
5. A verification method: formal proof, empirical test, red team, documentary review, or mixed.
6. Content-addressed evidence with provenance.
7. Whether counterexample search was completed and the result: supported, refuted, or inconclusive.

For a FORMAL_PROOF claim, a content-addressed proof artifact and named prover/version are mandatory. A proof establishes only the encoded proposition under the formalization's assumptions. It does not establish that the formalization captures the real deployment, that assumptions hold in production, or that other components are safe.

A test or red-team result is evidence about tested cases and conditions. It is not a proof that no untested failure exists.

## Threat model and control review

Every packet must include threat scenarios, attack surfaces, controls, residual risk, and test-evidence references. Auditors should consider, where applicable:

- prompt injection and untrusted retrieved content;
- tool misuse, privilege escalation, and unauthorized external actions;
- deceptive or goal-directed behavior and failures of oversight;
- data poisoning, leakage, privacy, and provenance failures;
- distribution shift, capability changes, and model/version drift;
- failures across memory, orchestration, multi-agent coordination, and human handoffs;
- monitoring failure, incident response failure, and inability to stop or roll back the system.

The validator checks that these fields are present; it does not determine whether the threat model is complete or controls are effective.

## Auditor independence and evidence

The packet is signed using Ed25519. The public key must be supplied by an external trusted-auditor registry; a key embedded in the packet is never trusted. The auditor must disclose qualifications, organization, independence assessment, conflicts, and evidence-access limitations.

A valid signature authenticates the packet to an enrolled key. It does not prove the auditor's competence, independence, honesty, or the truth of the findings. Those require external governance review.

The design also requires stakeholder engagement, evidence access, a declared audit scope, and post-audit actions. This reflects broader AI-audit guidance emphasizing independent auditors, access to evidence, stakeholder engagement, performance/scenario testing, and follow-up actions.

## Machine-readable gate

Module: src/imia/ai_system_audit.py

API:
- sign_ai_system_audit(packet, private_key_raw, auditor_key_id, auditor_identity)
- validate_ai_system_audit(packet, trusted_auditor_keys=...)

The validator returns ELIGIBLE_FOR_INDEPENDENT_AUDIT_REVIEW only when the packet structure, required declarations, content hashes, and signature pass. It never returns a safety certification or promotes a claim.

The reported audit conclusion (PASS_WITHIN_SCOPE, CONDITIONAL, FAIL, or INCONCLUSIVE) remains the auditor's declared conclusion. This structural validator does not independently adjudicate it.

## Explicit non-claims

M74 does not:
- certify an AI system as safe, aligned, secure, fair, or compliant;
- prove that a model will behave safely in all contexts;
- prove the completeness of a threat model or the effectiveness of mitigations;
- validate a proof artifact's mathematical correctness merely because its digest exists;
- prove that the formal specification matches deployed behavior;
- authenticate deployment identity or runtime measurements beyond the signed packet;
- replace external technical, legal, domain-expert, or stakeholder review.

## Test coverage

Tests cover a signed eligible packet, signature tampering, missing trust enrollment, same-organization rejection, formal-proof evidence requirements, missing system-boundary declarations, and fail-closed handling of malformed input.

## Reference basis

- Jacob Tsimerman / Jacob Zimmerman and David Duvenaud, public discussion on formal methods and formal verification for AI safety, including the idea of mathematically constraining what software is permitted to do: https://ceointerviews.ai/interview/3146760/ (see transcript around 1:11:58).
- International Panel on the Information Environment, Towards A Global AI Auditing Framework: Assessment and Recommendations (2024): https://www.ipie.info/research/sr2024-3
- Mökander et al., Auditing large language models: a three-layered approach, AI and Ethics (2024): https://doi.org/10.1007/s43681-023-00289-2

These references inform the design; they do not imply endorsement of IMIA or M74.
