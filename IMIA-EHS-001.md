# IMIA — Master Matrix of All Eventualities

**Specification ID:** IMIA-EHS-001  
**Status:** Proposed engineering specification  
**Scope:** Evidence acquisition, source verification, mathematical claim extraction, contradiction investigation, gap detection, verification, and research coordination.

## Purpose

Make IMIA capable of handling successful research workflows as well as incomplete, ambiguous, conflicting, invalid, unexpected, and adversarial situations.

This is a proposed engineering specification—not a claim that these capabilities have already been implemented.

## 1. Source acquisition and identity matrix

| ID | Eventuality | Detection mechanism | Required system response | Final state |
|---|---|---|---|---|
| S01 | Source found and verified | DOI and metadata match | Register source | Verified |
| S02 | Source found, no DOI | Title, author, publisher checks | Register alternative identifier | Partially verified |
| S03 | DOI invalid | DOI resolution failure | Quarantine identity | Unverified |
| S04 | DOI resolves to another paper | Metadata mismatch | Flag identity conflict | Conflicting |
| S05 | Duplicate source | DOI or identifier match | Merge references, preserve records | Deduplicated |
| S06 | Possible duplicate | Similar title/authors | Request deeper comparison | Review required |
| S07 | Metadata incomplete | Missing fields | Search alternative providers | Incomplete |
| S08 | Metadata disagreement | Provider comparison | Preserve competing metadata | Conflicting |
| S09 | Source inaccessible | Download or access failure | Retry alternative provider | Access limited |
| S10 | Paywalled source | Access restriction | Use lawful metadata/abstract access | Restricted |
| S11 | Source unavailable | Dead link or removed document | Search archived metadata and versions | Unavailable |
| S12 | Preprint and published version differ | Version comparison | Link versions, compare claims | Versioned |
| S13 | Source is withdrawn | Publisher status notice | Preserve history and flag | Withdrawn |
| S14 | Source is retracted | Retraction notice | Flag all dependent evidence | Retracted |
| S15 | Correction issued | Correction notice | Reassess affected claims | Corrected |
| S16 | Expression of concern | Publisher notice | Reduce trust and escalate | Concern |
| S17 | Source identity cannot be established | Conflicting identifiers | Prevent acceptance as verified | Quarantined |

## 2. Mathematical claim extraction matrix

| ID | Eventuality | Detection | Required response | Claim status |
|---|---|---|---|---|
| M01 | Explicit theorem found | Theorem structure detected | Extract statement and assumptions | Extracted |
| M02 | Definition found | Definition pattern detected | Register definition | Extracted |
| M03 | Conjecture found | Conjecture language detected | Preserve conjectural status | Conjecture |
| M04 | Lemma or proposition found | Mathematical structure detected | Extract dependencies | Extracted |
| M05 | Counterexample found | Explicit counterexample detected | Link to challenged claim | Counterexample |
| M06 | Open problem found | Explicit open-problem statement | Register unresolved problem | Open |
| M07 | Mathematical notation corrupted | Parsing/OCR validation | Preserve original and request review | Uncertain |
| M08 | Assumptions omitted | Incomplete theorem context | Retrieve surrounding sections | Incomplete |
| M09 | Proof missing | Proof reference absent | Record unverified proof status | Unverified |
| M10 | Proof referenced elsewhere | Citation/dependency detected | Retrieve referenced proof | Pending |
| M11 | Multiple theorem versions | Version comparison | Preserve each version | Versioned |
| M12 | Ambiguous notation | Multiple interpretations | Generate alternatives | Ambiguous |
| M13 | Definitions differ | Definition comparison | Separate mathematical contexts | Scope-dependent |
| M14 | Claim extraction uncertain | Confidence below threshold | Human review | Review required |
| M15 | Claim cannot be extracted | Parser failure | Retain source and failure record | Unprocessed |

## 3. Contradiction and competing-evidence matrix

| ID | Eventuality | Detection | Required response | Classification |
|---|---|---|---|---|
| C01 | Two claims agree | Logical comparison | Link supporting claims | Compatible |
| C02 | Claims appear contradictory | Opposing conclusions | Compare assumptions | Potential contradiction |
| C03 | Different mathematical domains | Domain comparison | Separate domains | Scope difference |
| C04 | Different definitions | Definition comparison | Normalize cautiously | Definition difference |
| C05 | Different boundary conditions | Assumption comparison | Compare valid domains | Conditional |
| C06 | One claim is a special case | Logical implication analysis | Establish relationship | Compatible |
| C07 | One claim generalizes another | Dependency analysis | Link generalization | Generalization |
| C08 | One claim refines another | Formal comparison | Record refinement | Compatible |
| C09 | Computational results disagree | Reproducibility testing | Re-run and inspect methods | Computational discrepancy |
| C10 | Proofs appear inconsistent | Proof dependency analysis | Independent verification | Unresolved |
| C11 | Explicit counterexample challenges theorem | Counterexample validation | Test theorem assumptions | Potential falsification |
| C12 | Assumptions are jointly impossible | Consistency analysis | Separate vacuous results from meaningful claims | Inconsistent assumptions |
| C13 | Genuine logical inconsistency | Formal proof of incompatibility | Escalate for expert review | Established inconsistency |
| C14 | Evidence is insufficient to decide | Evidence assessment | Preserve uncertainty | Undetermined |
| C15 | Literature contains opposing conclusions | Multi-source analysis | Preserve both positions | Disputed |

**Critical rule:** Two statements that look contradictory are not necessarily contradictory. IMIA must compare their definitions, assumptions, domains, and logical conditions before classifying them.

## 4. Evidence quality and reliability matrix

| ID | Eventuality | System response | Evidence treatment |
|---|---|---|---|
| E01 | Strong direct evidence | Register and assess | High relevance |
| E02 | Indirect evidence | Record limitations | Indirect |
| E03 | Evidence supports claim | Link supporting relationship | Supporting |
| E04 | Evidence contradicts claim | Link opposing relationship | Contradicting |
| E05 | Evidence qualifies claim | Record conditions | Qualifying |
| E06 | Evidence is inconclusive | Preserve uncertainty | Inconclusive |
| E07 | Evidence comes from same underlying study | Detect shared provenance | Non-independent |
| E08 | Multiple independent studies agree | Verify independence | Independently supported |
| E09 | Evidence is outdated | Check newer publications | Potentially stale |
| E10 | Evidence is retracted | Reassess dependencies | Invalidated or restricted |
| E11 | Evidence is corrected | Reassess affected claims | Revised |
| E12 | Evidence is based on simulation | Label computationally derived | Not empirical confirmation |
| E13 | Evidence is based on expert opinion | Identify its nature | Opinion |
| E14 | Evidence has methodological limitations | Extract limitations | Qualified |
| E15 | Evidence cannot be reproduced | Flag reproducibility failure | Unconfirmed |
| E16 | Evidence source is unknown | Reject unsupported attribution | Unverified |

## 5. Topological gap detection matrix

| ID | Eventuality | Detection method | System response |
|---|---|---|---|
| T01 | Missing graph edge | Expected relationship absent | Create candidate gap |
| T02 | Missing node | Required entity absent | Create structural gap |
| T03 | Missing higher-order relationship | Simplicial analysis | Create higher-order gap |
| T04 | Missing topological invariant | Invariant comparison | Flag mathematical gap |
| T05 | Missing boundary structure | Boundary analysis | Flag constraint gap |
| T06 | Missing connectivity | Component analysis | Flag connectivity gap |
| T07 | Missing cycle | Homology analysis | Investigate potential gap |
| T08 | Missing higher-dimensional hole | Persistent homology | Investigate higher-dimensional gap |
| T09 | Missing mapping between disciplines | Cross-domain comparison | Create translation gap |
| T10 | Missing theorem dependency | Dependency graph analysis | Create dependency gap |
| T11 | Apparent gap is already represented differently | Semantic and structural comparison | Resolve false positive |
| T12 | Gap is due to missing data | Evidence coverage analysis | Mark observationally incomplete |
| T13 | Gap is mathematically impossible | Constraint analysis | Mark impossible |
| T14 | Gap is mathematically possible but unproven | Formal investigation | Mark unresolved |
| T15 | Gap is supported by counterexample | Independent verification | Escalate severity |
| T16 | Gap disappears under revised assumptions | Recompute topology | Mark conditional/resolved |
| T17 | Gap changes under parameter variation | Stability analysis | Mark parameter-sensitive |
| T18 | Gap is unstable across data samples | Sensitivity analysis | Reduce confidence |
| T19 | Multiple gaps share a dependency | Dependency graph | Identify root gap |
| T20 | Gap has downstream consequences | Impact propagation | Increase priority |

## 6. Hypothesis and research investigation matrix

| ID | Eventuality | System response |
|---|---|---|
| H01 | No hypothesis generated | Request additional evidence or domain constraints |
| H02 | One hypothesis generated | Record and evaluate |
| H03 | Multiple competing hypotheses | Maintain separate hypotheses |
| H04 | Hypothesis contradicts established mathematics | Reject or reformulate |
| H05 | Hypothesis is mathematically plausible | Send for formal analysis |
| H06 | Hypothesis is computationally testable | Create reproducible experiment |
| H07 | Simulation supports hypothesis | Mark computationally supported |
| H08 | Simulation contradicts hypothesis | Record negative result |
| H09 | Hypothesis cannot be tested with available data | Mark data-limited |
| H10 | Hypothesis depends on unknown assumptions | Identify proof obligations |
| H11 | Hypothesis has no independent evidence | Mark unconfirmed |
| H12 | Independent experiment supports hypothesis | Update evidence status |
| H13 | Independent replication fails | Reassess hypothesis |
| H14 | New evidence changes hypothesis | Preserve previous version and revise |
| H15 | Hypothesis is falsified | Retain historical record and mark falsified |

## 7. Formal verification matrix

| ID | Eventuality | Required response |
|---|---|---|
| V01 | Lean proof succeeds | Record machine-checked proof |
| V02 | Lean proof fails | Record failure and diagnostics |
| V03 | Theorem statement cannot be encoded | Mark formalization incomplete |
| V04 | Required definitions are missing | Create dependencies |
| V05 | Required theorem is unavailable | Create proof obligation |
| V06 | Proof depends on an unverified axiom | Flag assumption |
| V07 | Proof uses inconsistent assumptions | Reject meaningful verification claim |
| V08 | Proof verifies a different proposition | Flag proposition mismatch |
| V09 | Proof is valid under restricted conditions | Record conditional result |
| V10 | Proof is independently checked | Record independent verification |
| V11 | Formal proof and empirical evidence disagree | Investigate model assumptions |
| V12 | Simulation passes but formal proof fails | Keep computational and formal statuses separate |
| V13 | Formal proof passes but scientific assumptions are questionable | Flag scientific validity separately |
| V14 | Dependency changes break proof | Re-run dependent proofs |
| V15 | Proof environment changes | Reproduce using pinned versions |

## 8. Autonomous agent and orchestration matrix

| ID | Eventuality | System response |
|---|---|---|
| A01 | Agent completes successfully | Validate and register output |
| A02 | Agent times out | Retry within limits |
| A03 | Agent returns malformed output | Reject and log |
| A04 | Agent returns unsupported claim | Require provenance |
| A05 | Two agents disagree | Initiate comparison |
| A06 | Agent repeats previous work | Detect duplicate task |
| A07 | Agent enters infinite research loop | Stop through budget limits |
| A08 | Provider unavailable | Switch provider where appropriate |
| A09 | Agent confidence is low | Escalate |
| A10 | Agent attempts unauthorized action | Block and audit |
| A11 | Agent encounters prompt injection | Treat retrieved content as untrusted |
| A12 | Agent output cannot be reproduced | Mark unverified |
| A13 | Agent modifies an accepted claim | Require versioned review |
| A14 | Agent requests experiment execution | Require authorization |
| A15 | Agent proposes physical laboratory action | Human approval required |

## 9. Infrastructure, security and data integrity matrix

| ID | Eventuality | Required response |
|---|---|---|
| I01 | Database unavailable | Stop writes safely and retry |
| I02 | Database corruption | Restore verified backup |
| I03 | Network interruption | Retry with backoff |
| I04 | Provider rate limit | Apply throttling |
| I05 | API credentials expire | Alert administrator |
| I06 | Unauthorized access | Block and audit |
| I07 | Data leakage risk | Enforce access controls |
| I08 | Malicious PDF or document | Sandbox parsing |
| I09 | Prompt injection in source | Isolate document instructions |
| I10 | Duplicate concurrent task | Apply idempotency controls |
| I11 | Partial transaction failure | Roll back or recover |
| I12 | Provenance missing | Reject evidence acceptance |
| I13 | Audit record modification | Detect tampering |
| I14 | Backup failure | Alert and retry |
| I15 | Software dependency vulnerability | Patch and test |
| I16 | Model version changes | Record model and prompt versions |
| I17 | Schema migration failure | Roll back migration |
| I18 | Resource exhaustion | Apply quotas and queue limits |

## 10. Knowledge-state transition matrix

IMIA must not collapse every research result into a simple true/false label.

| Current state | Event | Permitted next state |
|---|---|---|
| Discovered | Identity verified | Verified source |
| Verified source | Claim extracted | Represented |
| Represented | Structural analysis | Detected |
| Detected | Hypothesis generated | Hypothesized |
| Hypothesized | Computational test | Computed |
| Computed | Formal proof succeeds | Formally verified |
| Computed | Experiment supports claim | Experimentally supported |
| Experimentally supported | Independent replication | Independently replicated |
| Any accepted state | New contradictory evidence | Disputed / under review |
| Any state | Source retracted | Integrity review |
| Any state | Extraction found erroneous | Corrected / superseded |
| Any unresolved state | Insufficient information | Remains unresolved |

**Important:** These states are not a simple ladder. Experimental support and formal verification are different dimensions. A theorem can be formally verified while its application to a physical system remains empirically untested.

## 11. Gap severity and priority matrix

The proposed Gap Severity Index is:

\[
GSI=100(w_TT+w_CC+w_EE+w_UU+w_DD)
\]

Where:
- \(T\): topological discrepancy.
- \(C\): constraint violation.
- \(E\): evidence deficiency.
- \(U\): uncertainty.
- \(D\): downstream dependency impact.

Each input should be normalized to a documented scale, such as 0–1. The weights must sum to 1.

| GSI | Proposed classification | Action |
|---|---|---|
| 0–19 | Minimal | Monitor |
| 20–39 | Low | Queue for review |
| 40–59 | Moderate | Investigate |
| 60–79 | High | Prioritize research |
| 80–100 | Critical | Immediate expert review |

These are proposed operating thresholds, not validated scientific cutoffs.

**Critical safeguard:** Absence of evidence must not automatically be interpreted as evidence of a missing mathematical relationship.

## 12. Final system outcome matrix

| Scenario | IMIA outcome |
|---|---|
| Everything verified and consistent | Accept and register |
| Source valid, claims incomplete | Preserve partial result |
| Claims extracted, proof missing | Create proof obligation |
| Claims conflict | Investigate contradiction |
| Mathematical gap confirmed | Create validated gap record |
| Mathematical gap suspected | Create candidate gap |
| Evidence insufficient | Preserve uncertainty |
| Hypothesis computationally supported | Mark computed |
| Hypothesis formally proved | Mark formally verified |
| Hypothesis experimentally supported | Mark experimentally supported |
| Independent replication succeeds | Mark independently replicated |
| New evidence invalidates conclusion | Reopen investigation |
| Source retracted | Reassess dependent claims |
| Agent output unreliable | Quarantine output |
| System cannot determine outcome | Escalate to human review |

## 13. Master decision flow

```mermaid
flowchart TD
    A[Research objective] --> B[Acquire sources]
    B --> C{Source identity verified?}
    C -- No --> D[Quarantine / investigate]
    C -- Yes --> E[Check publication integrity]
    E --> F{Integrity issue?}
    F -- Yes --> G[Flag and reassess]
    F -- No --> H[Extract mathematical claims]
    G --> H
    H --> I{Claims sufficiently extracted?}
    I -- No --> J[Retry / human review]
    I -- Yes --> K[Normalize definitions and assumptions]
    J --> H
    K --> L[Evaluate evidence]
    L --> M[Investigate contradictions]
    M --> N[Analyze topology and dependencies]
    N --> O{Candidate gap detected?}
    O -- No --> P[Record current coverage]
    O -- Yes --> Q[Classify and score gap]
    Q --> R[Generate hypotheses]
    R --> S[Computational investigation]
    S --> T[Formal verification]
    T --> U[Independent validation]
    U --> V{Resolution established?}
    V -- No --> W[Preserve uncertainty / escalate]
    V -- Yes --> X[Update knowledge state]
    P --> Y[Recompute topology]
    W --> Y
    X --> Y
    Y --> Z[Next research cycle]
    Z --> B
```

## 14. Universal requirements — no silent failure

Every event in the system should produce a structured record containing:

| Field | Purpose |
|---|---|
| `event_id` | Unique event identifier |
| `event_type` | Type of eventuality |
| `entity_id` | Affected source, claim, gap, or task |
| `timestamp` | When it happened |
| `detection_method` | How it was detected |
| `input_snapshot` | Relevant original input |
| `system_action` | What IMIA did |
| `previous_state` | State before the event |
| `new_state` | State after the event |
| `confidence` | Detection confidence |
| `provenance` | Supporting sources and records |
| `agent_version` | Agent/model version |
| `review_required` | Whether human review is needed |
| `resolution_status` | Open, resolved, rejected, or unresolved |

## 15. Final architectural principle

# IMIA must be uncertainty-aware, failure-aware and evidence-governed.

1. **Detect** — Identify structural, mathematical and evidential gaps.
2. **Distinguish** — Separate facts, assumptions, hypotheses and uncertainty.
3. **Investigate** — Research, calculate, compare and verify.
4. **Validate** — Require reproducibility, provenance and independent review.
5. **Preserve** — Keep historical versions, negative findings and unresolved questions.
6. **Improve** — Recompute the knowledge topology as evidence changes.

## Implementation recommendation

Use these matrices as the basis for an IMIA *Eventuality and Exception Handling Specification* (`IMIA-EHS-001`). Every event should map to a detection rule, response policy, state transition, audit record, test case and acceptance criterion. This turns “all eventualities” from a descriptive checklist into an implementable, testable engineering system.

No finite matrix can guarantee every unforeseen situation. IMIA also needs a universal fallback:

**unknown event → contain → preserve evidence → avoid unsupported conclusions → escalate → learn through a versioned rule update.**
