# IMIA-RH-001 — Riemann Hypothesis Proof Review and Exposition Dossier

**Version:** 0.1.0  
**Prepared:** 2026-12-26  
**Campaign type:** External proof review, formal artifact reproduction, mathematical exposition  
**Claim state:** UNDER_REVIEW  
**Solution claim by IMIA:** false  
**Clay prize status:** Not awarded in this dossier  
**Review status:** Not independently completed by IMIA

## 1. Purpose

The Riemann Hypothesis campaign must respond to the public proof announcement by Levent Alpöge on 20 November 2026 and the subsequent Lean/Mathlib community statement. CMI's 23 December 2026 update describes the announcement as historically significant while emphasizing that the path to rigorous human understanding remains arduous and that CMI will monitor it.

IMIA-RH-001 does **not** claim to have discovered, authored, independently verified, or explained the announced proof. Its objective is to build an auditable research package that can organize source intake, reproduce the formal artifact, compare theorem scope, expose dependencies, support adversarial review, and produce a mathematically faithful human exposition.

## 2. Primary sources and evidence classification

| Source | What it supports | What it does not establish |
|---|---|---|
| [CMI update, 23 Dec 2026](https://www.claymath.org/news/millennium-prize-problems-update-2/) | CMI's current public description of the RH announcement and its monitoring posture | CMI acceptance or prize award |
| [Lean/Mathlib community statement, 21 Nov 2026](https://leanprover-community.github.io/blog/posts/2026-11-21-lean-verification-of-riemann-hypothesis/) | Community-reported formal verification and confidence in the encoded proof and statement | Human mastery of every mathematical idea or Clay prize adjudication |
| [CMI official RH problem page](https://www.claymath.org/millennium/riemann-hypothesis/) | Official problem-description source to be frozen and transcribed | A claim-specific theorem-to-statement match |
| [Independent verification repository](https://github.com/Hertaspace/alpoge-rh-lean-verification) | A lead for independent build and axiom inspection | Independent mathematical exposition unless its exact results are inspected and documented |

All external sources are leads until their exact versions, contents, and provenance are captured in the campaign evidence ledger. This dossier does not treat links alone as authenticated evidence.

## 3. Frozen target and scope

The canonical target is the exact official Clay statement, including the definition of the zeta function, analytic continuation, the meaning of nontrivial zero, and the universal quantifier over all such zeros. The familiar shorthand is:

> Every nontrivial zero of the analytically continued Riemann zeta function has real part equal to one half.

This shorthand is not a substitute for the official statement. Before any equivalence judgment, two reviewers must independently transcribe the official statement and record the source URL, retrieval date, source artifact digest, definitions, hypotheses, quantifiers, and conclusion.

## 4. Research questions

- **RQ1 — Statement fidelity:** Does the formal theorem encode exactly the official Clay target, with no weakened domain, hidden assumptions, or omitted cases?
- **RQ2 — Reproducibility:** Can a clean environment reproduce the published Lean build from pinned source and dependency revisions?
- **RQ3 — Dependency transparency:** What axioms, imported theorems, classical principles, external certificates, and build assumptions are in the transitive dependency closure?
- **RQ4 — Mathematical architecture:** What are the proof's major conceptual reductions, intermediate theorems, and decisive estimates?
- **RQ5 — Independent reconstruction:** Can an independent reviewer reconstruct the key mathematical argument without relying solely on elaborated Lean code?
- **RQ6 — Exposition:** Can the proof be translated into a coherent human-readable argument while preserving all quantifiers and dependencies?
- **RQ7 — Simplification and reuse:** Which lemmas or techniques can be isolated, simplified, generalized, or reused in other areas?

## 5. Topological Gap Analysis (TGA-Ω)

The following are review gaps, not assertions that the announced proof is defective.

| Gap ID | Review gap | Required evidence to close |
|---|---|---|
| RH-G1 | Exact source and version provenance | Archived source identifiers, commit hashes, artifact digests, authorship and version history |
| RH-G2 | Official-statement transcription | Two independent transcriptions and a reviewed field-by-field scope comparison |
| RH-G3 | Formal build reproducibility | Clean build log, pinned Lean/Mathlib revisions, environment details, independent replay |
| RH-G4 | Axiom and dependency audit | Transitive imports, axiom inventory, dependency graph, reviewer interpretation |
| RH-G5 | Proof architecture and mathematical explanation | Dependency DAG, lemma map, definitions, conceptual reductions, explanatory notes |
| RH-G6 | Independent reconstruction and adversarial review | Named reviewer reports, counterargument log, resolved/remaining objections |
| RH-G7 | Publication-ready exposition | Human-reviewed manuscript, references, theorem mapping, limitations, reproducibility package |

A gap is closed only by a traceable evidence item reviewed under the repository's claim-governance rules. A checklist completion or passing CI run is not sufficient by itself.

## 6. TECT-X claim governance

Maintain separate records for:

1. the public announcement;
2. the published formal artifact;
3. the formal checker/build result;
4. the theorem-to-official-statement comparison;
5. independent mathematical review;
6. human-readable exposition;
7. Clay prize evaluation and award status.

The public proof announcement may be recorded as a source-backed external claim. It must not be silently converted into an IMIA-verified theorem. The existing IMIA Lean adapter records proof evidence but is not itself a Lean kernel runner; a successful IMIA software test does not execute or validate the external proof.

Suggested states for this campaign:

- `SOURCE_IDENTIFIED`
- `ARTIFACT_INGESTED`
- `BUILD_REPRODUCED`
- `DEPENDENCIES_AUDITED`
- `STATEMENT_MATCH_REVIEWED`
- `MATHEMATICAL_REVIEW_IN_PROGRESS`
- `INDEPENDENTLY_EXPLAINED`
- `PUBLICATION_READY`

Each transition requires evidence IDs, reviewer identity, timestamp, artifact version, and a rationale. No automatic promotion is permitted.

## 7. Work packages and acceptance criteria

### WP1 — Source intake and provenance

- Identify the exact canonical Lean repository and commit associated with the announced proof.
- Capture source, license, toolchain, dependency lockfiles, build instructions, theorem declaration, and provenance.
- Preserve a content-addressed manifest.

**Acceptance:** A second researcher can identify the exact artifact version without relying on a mutable branch name.

### WP2 — Formal reproduction

- Rebuild in a clean, documented environment.
- Record exact commands, toolchain, dependency revisions, environment, output, and exit status.
- Independently replay from a fresh checkout.

**Acceptance:** Reproducible build evidence is available and independently inspected. Do not infer mathematical exposition or statement fidelity from build success alone.

### WP3 — Dependency and axiom audit

- Export the theorem's transitive dependency closure.
- Inventory axioms and any admitted or externally trusted components.
- Distinguish Lean kernel checking from external build infrastructure and source-generation tooling.

**Acceptance:** A reviewer can inspect the complete declared dependency and axiom inventory and understand the trust boundary.

### WP4 — Statement comparison

- Freeze the exact Clay statement.
- Extract the exact Lean declaration and all relevant definitions.
- Compare domains, hypotheses, quantifiers, definitions, and conclusion.
- Have two human reviewers inspect the comparison.

**Acceptance:** A documented, reviewed scope comparison with every mismatch or unresolved ambiguity explicit.

### WP5 — Mathematical architecture and exposition

- Build a proof dependency DAG.
- Identify major lemmas, reductions, analytic tools, and the decisive mathematical innovations.
- Draft a human-readable proof outline, then a detailed exposition.
- Mark any step not yet understood rather than paraphrasing it as established.

**Acceptance:** A domain expert can trace every exposition claim to a formal declaration or cited mathematical source.

### WP6 — Adversarial review and independent reconstruction

- Search for hidden assumptions, statement mismatches, circular dependencies, untrusted axioms, and gaps in the human explanation.
- Invite independent reconstruction of key lemmas.
- Record objections, counterexamples, responses, and unresolved issues.

**Acceptance:** Review reports and responses are public or archived with appropriate permissions; unresolved issues remain visible.

### WP7 — Publication package

- Prepare the exposition, source map, proof dependency map, reproducibility manifest, and review log.
- State clearly what is reproduced, what is understood, what remains under review, and what IMIA contributed.
- Obtain author and reviewer permissions for included material.

**Acceptance:** The package is internally consistent, source-cited, independently reviewable, and does not imply Clay prize recognition.

## 8. Metrics

Report only measured values, with denominators and methods:

- formal build reproducibility rate;
- percentage of theorem dependencies with reviewed provenance;
- percentage of scope fields independently checked;
- number of unresolved axiom/dependency questions;
- number of major proof steps with independent human explanations;
- number of independent reconstruction attempts and outcomes;
- adversarial issues opened, resolved, and unresolved;
- time required for a reviewer to reconstruct the proof architecture.

Do not invent baseline values. Do not use citation count, token count, or number of Lean declarations as a proxy for proof correctness or understanding.

## 9. Publication plan

Proposed paper title:

**From Formal Verification to Mathematical Understanding: An Auditable Review Protocol for the Riemann Hypothesis Proof Announcement**

The paper should focus on the review protocol, provenance, scope comparison, reproducibility, dependency analysis, and mathematical exposition. It must not claim an independent proof of RH unless IMIA researchers actually produce and independently validate one.

Proposed sections:

1. Introduction and historical context
2. Exact official problem statement
3. Proof-artifact provenance and formal trust boundary
4. Reproducibility protocol
5. Dependency and axiom analysis
6. Theorem-to-statement comparison
7. Mathematical architecture and exposition
8. Adversarial and independent review
9. Results and limitations
10. Reproducibility appendix

## 10. Current limitations and next actions

At dossier creation, IMIA has not ingested the complete canonical proof artifact, reproduced its build, audited its complete dependencies, independently compared the theorem statement, or produced an independent human exposition. These are open tasks, not completed results.

Immediate next action: resolve the canonical source repository and exact proof commit from the primary announcement and Lean community statement; then create a content-addressed intake record before attempting a clean build.

## 11. Change log

- 2026-12-26: Initial dossier created. Updated campaign routing to proof review and exposition in light of CMI's 23 December update. No independent proof validation is claimed.
