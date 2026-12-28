# R25.1 — DRAT semantic contract and adjudication state model

**Status:** proposed contract; not an implementation or compatibility claim.  
**Parent:** R25, merged by PR #1016.  
**Isolation:** this document does not modify E25, E17, E18, E19, existing checker code, or the P-vs-NP research route.

## 1. Decision

R25 must not use a single unqualified Boolean such as `valid`, `accepted`, or `UNSAT` as its semantic model.

The adjudication record shall preserve three logically separate dimensions:

1. **Input interpretation** — whether exact bytes were parsed under a named profile.
2. **Derivation evaluation** — whether every evaluated proof operation is valid under that profile.
3. **Refutation completion** — whether the profile's terminal condition was reached after a valid derivation.

Operational execution status is a fourth, orthogonal dimension. It must not be confused with semantic rejection.

This layered model is the normative R25.1 proposal. The six labels in the parent R25 document are presentation-level outcomes only and must be derived from the fields below; they are not the authoritative stored state.

## 2. Typed state model

### 2.1 Interpretation

```text
Interpretation =
    Parsed(profile_id, grammar_version, parsed_object_digest)
  | InvalidSyntax(diagnostic_code, byte_offset?)
  | UnsupportedFeature(feature_id, byte_offset?)
  | NotEvaluated(reason)
```

- `InvalidSyntax` means the input violates the grammar of the selected profile.
- `UnsupportedFeature` means the bytes are recognized as requesting a feature outside the implementation's declared capability. It is not a claim that the proof is mathematically invalid.
- A profile mismatch or missing profile identity is an adjudication/configuration error, not a proof rejection.

### 2.2 Derivation evaluation

```text
Derivation =
    ValidPrefix(operations_evaluated)
  | InvalidStep(operation_index, rule_id, diagnostic_code)
  | NotEvaluated(reason)
```

`ValidPrefix(n)` means exactly the first `n` operations were evaluated and each was valid under the selected profile. It says nothing by itself about whether the trace is a complete refutation.

An execution that stops before the requested evaluation is complete must not be represented as `ValidPrefix` unless the record explicitly identifies the exact prefix that was fully evaluated and makes clear that the full input was not evaluated.

### 2.3 Completion

```text
Completion =
    TerminalEmptyClause(operation_index)
  | NoTerminalEmptyClause
  | NotEvaluated(reason)
```

The terminal condition must be defined by the immutable profile. For the initial text-DRAT profile, the precise behavior for records after the first empty clause, malformed trailing bytes, and proof termination must be fixed by a profile decision and conformance evidence. Do not silently assume that physical end-of-file is always the completion rule.

### 2.4 Execution

```text
Execution =
    Finished(exit_code, duration_ms)
  | TimedOut(limit_ms)
  | Crashed(signal_or_code)
  | ResourceLimited(resource, limit)
  | MissingResult(reason)
```

Preserve raw process status, stdout, stderr, command argument vector, environment identity, and timestamps. A timeout or crash is `Inconclusive`, not `InvalidDerivation`.

## 3. Derived adjudication result

The following projection is allowed only after consistency checks:

| Conditions | Derived result |
|---|---|
| Parsed; full derivation evaluated and valid; terminal empty clause reached; execution finished | `ValidCompleteRefutation` |
| Parsed; evaluated prefix valid; no terminal empty clause established; execution finished | `ValidDerivationPrefix` |
| Syntax violation established by the selected grammar | `InvalidSyntax` |
| Parsed; an evaluated proof operation violates the selected semantics | `InvalidDerivation` |
| A required feature is outside the declared implementation profile | `UnsupportedProfileFeature` |
| Timeout, crash, resource limit, missing result, profile ambiguity, or contradictory/incomplete evidence | `Inconclusive` |

Precedence and consistency rules:

1. Do not report a complete refutation unless interpretation is parsed, all required operations have been evaluated as valid, and the profile completion condition is met.
2. Do not report invalid derivation when the input was not parsed under the selected profile.
3. Do not convert unsupported syntax/features into invalid derivation.
4. Do not convert execution failure into semantic invalidity.
5. If evidence fields contradict one another, the derived result is `Inconclusive` with a consistency diagnostic; never choose the more favorable status.
6. A valid prefix is not an UNSAT certificate.
7. The original formula identity must be bound to the proof evaluation. A terminal empty clause for an unrelated or substituted formula is not a valid refutation of the recorded input.

## 4. Profile contract

Every run must bind to an immutable profile descriptor containing:

- profile identifier and semantic version;
- grammar identifier/version and byte encoding;
- clause and literal representation;
- addition rules, including RUP/RAT pivot interpretation;
- deletion semantics, including multiplicity, absent-clause behavior, and unit deletion;
- tautology and duplicate-literal treatment;
- comment and whitespace rules;
- terminal empty-clause and post-terminal-record behavior;
- integer bounds and overflow behavior;
- unsupported feature registry;
- authoritative specification references and exact revisions/digests.

### Open profile blockers

The existing `DRAT_SPECIFICATION_PROFILE.md` records unresolved differences, including physical-line versus token-stream framing, duplicate-clause multiplicity, deletion behavior, and records after the first empty clause. R25.1 does not resolve these by assertion.

Before the profile can be frozen, each blocker requires:
1. a source-backed semantic decision;
2. a minimal fixture that distinguishes competing interpretations;
3. results from the pinned reference implementation, recorded with its exact revision and binary digest;
4. an explicit statement where reference behavior is implementation behavior rather than normative semantics;
5. review of the decision and its effect on existing E17/E18/E19 claims.

No profile may be called general DRAT conformance while these blockers remain unresolved.

## 5. Adjudication record contract

Proposed media type identifier: `imia.drat.adjudication.v1`.

Required top-level sections:

- `case`: immutable case ID, original formula/proof byte lengths, SHA-256 digests, and artifact references;
- `profile`: immutable profile ID/version and profile descriptor digest;
- `checker`: checker ID/version, source revision or binary digest, adapter ID/version, command, execution mode, and environment;
- `interpretation`: one typed interpretation state;
- `derivation`: one typed derivation state;
- `completion`: one typed completion state;
- `execution`: one typed execution state and raw process metadata;
- `observations`: raw stdout/stderr and checker-native result, preserved without lossy normalization;
- `adjudication`: derived outcome, rule version, diagnostics, reviewer/reproducer identity, and rationale;
- `reproduction`: replay identity, target commit, environment, artifact digest, and result;
- `history`: append-only correction/supersession events referencing prior record digests.

Validation must reject missing required identity fields, digest mismatch, unknown enum values, unsafe artifact paths, impossible state combinations, unpinned checker identity, and profile versions not present in the registry.

A correction must create a new record/event referencing the prior digest. Never overwrite original evidence.

## 6. Disagreement handling

Checker disagreement is a retained research object, not a vote.

For each disagreement:
1. preserve original exact bytes and all raw checker observations;
2. verify profile and adapter identity before attributing semantic disagreement;
3. classify the disagreement as parser, profile, operation semantics, completion rule, adapter, checker, environment, or unresolved;
4. minimize only into a child case with parent digest and minimization procedure;
5. independently replay the original and minimized cases;
6. leave the cause unresolved when evidence cannot distinguish explanations.

Two or more checkers agreeing does not establish correctness. The reference checker is a comparator, not an infallible oracle.

## 7. Formal obligations and trust boundary

The Lean model should formalize the abstract profile semantics and prove, at minimum:

- each accepted proof transition preserves satisfiability;
- a sequence of accepted transitions preserves satisfiability of the initial formula;
- deriving the empty clause under the formal completion rule implies the initial formula is unsatisfiable;
- prefix validity alone does not imply unsatisfiability;
- unsupported-feature and operationally inconclusive states do not imply semantic invalidity;
- the derived complete-refutation outcome requires all three semantic dimensions to be satisfied.

The byte parser, integer conversions, Rust state machine, and evidence serialization are not verified by proving the abstract theorem. A separate refinement/translation proof is required to connect executable bytes and state transitions to the formal model. Until that bridge exists, label the abstract theorem and executable evidence separately.

## 8. Acceptance gates for R25.1

R25.1 is accepted as a specification milestone only when:

- [ ] The layered state model is reviewed and frozen.
- [ ] Every derived outcome has one unambiguous constructor rule.
- [ ] Contradictory and impossible state combinations are enumerated.
- [ ] The open profile blockers are assigned explicit decision owners and fixtures.
- [ ] The evidence schema is machine-readable and versioned.
- [ ] A prior-art comparison confirms that this exact contribution is not merely repackaging existing checker behavior.
- [ ] No runtime, unrestricted compatibility, formal refinement, or novelty claim is made from this document alone.

## 9. Non-goals and assurance boundary

R25.1 does not implement a checker, modify any executable code, change E25, establish DRAT soundness, establish full DRAT compatibility, or resolve P versus NP. Passing the specification review is not a test result. Every implementation and theorem obligation remains independently gated.

---

**Decision requested from reviewers:** approve, reject, or amend the layered semantic state model and identify any missing state that would make a complete-refutation claim unsound or an inconclusive run appear conclusive.
