# Milestone 37 — Autonomous Scientific Claim Adversarial Validation & Red-Team Assurance Ω

## Objective
Introduce deterministic red-team campaign planning and evidence-bound result compilation for scientific claims already under review or supported by evidence. This is an assurance workflow, not an automatic theorem falsifier or claim-state controller.

## Attack classes
- Assumption perturbation/removal
- Axiom-policy tightening
- Bounded counterexample search
- Artifact mutation/integrity challenge
- Alternate formalization
- Independent reproduction challenge
- Dependency and temporal-freshness challenge

Each planned challenge has a stable ID, explicit target, method description, scope, and canonical SHA-256 input digest. The same inputs produce the same plan.

## Result contract
Executed results require executor identity, method version, completion timestamp, and evidence references. A challenge can also be explicitly marked NOT_EXECUTED. Results bind to the planned challenge input digest and receive their own digest.

Outcomes include CHALLENGE_PASSED, CLAIM_REFUTED_WITHIN_DOMAIN, ASSUMPTION_SENSITIVE, AXIOM_POLICY_FAILURE, REPRODUCTION_DISAGREEMENT, INCONCLUSIVE, and NOT_EXECUTED.

## Report and TECT-X boundary
The report summarizes execution coverage, untested challenges, adverse findings, and evidence references. Adverse findings or incomplete coverage recommend FURTHER_TESTING; a fully executed campaign without adverse findings remains UNDER_REVIEW. No claim status is modified. A human reviewer must evaluate the report and authorize any TECT-X transition through the existing governance layer.

## Trust and scientific limitations
- A bounded counterexample refutes only the proposition within the stated tested domain and assumptions; it does not automatically establish unrestricted mathematical refutation.
- Surviving the listed challenges does not prove a claim true.
- The planner creates challenge specifications; it does not itself execute all attack classes. Execution adapters, counterexample engines, Lean runs, independent runners, trusted clocks, and evidence-store integrations must supply externally verifiable results.
- Executor metadata and evidence references are recorded, not cryptographically authenticated by this module.
- Campaign coverage is coverage of the planned challenge set, not proof that the adversarial search space is complete.
- No ProofRegistry mutation, automatic evidence revocation, or TECT-X state transition occurs.

## Tests authored
Eleven focused tests cover deterministic plans, invalid attack classes, identity requirements, challenge digests, bounded-refutation wording, execution provenance, explicit non-execution, coverage reporting, tamper/duplicate rejection, cross-campaign rejection, and non-automatic governance.
