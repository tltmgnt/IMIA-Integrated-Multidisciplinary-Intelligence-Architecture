//! DRAT certificate verification for exact DIMACS CNF byte sources.
//! Implements RUP, RAT (first literal as pivot), and clause deletion.
//! This is an executable checker; Lean correspondence is a separate obligation.
use crate::drat_adjudication::{
    adjudicate, Adjudication, Completion, Derivation, Execution, Interpretation, ProofOutcome,
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;
use std::time::Instant;

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct DratReport {
    pub status: &'static str,
    pub source_dimacs_sha256: String,
    pub proof_sha256: String,
    pub additions: usize,
    pub deletions: usize,
    pub ignored_deletions: usize,
    pub ignored_unit_deletions: usize,
    pub final_empty_clause: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DratError(pub String);

impl std::fmt::Display for DratError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for DratError {}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn is_tautology(clause: &[i64]) -> bool {
    clause.iter().any(|literal| clause.contains(&-*literal))
}

fn unit_propagates_unsat(db: &[Vec<i64>], assumptions: &[i64], vars: usize) -> bool {
    let mut values = vec![0i8; vars + 1];

    for &literal in assumptions {
        let variable = literal.unsigned_abs() as usize;
        if variable == 0 || variable > vars {
            return false;
        }
        let value = if literal > 0 { 1 } else { -1 };
        if values[variable] == -value {
            return true;
        }
        values[variable] = value;
    }

    loop {
        let mut changed = false;

        for clause in db {
            if is_tautology(clause) {
                continue;
            }

            let mut satisfied = false;
            let mut unassigned = 0;
            let mut last = 0;

            for &literal in clause {
                let value = values[literal.unsigned_abs() as usize];
                if value != 0 && ((literal > 0 && value == 1) || (literal < 0 && value == -1)) {
                    satisfied = true;
                    break;
                }
                if value == 0 {
                    unassigned += 1;
                    last = literal;
                }
            }

            if satisfied {
                continue;
            }
            if unassigned == 0 {
                return true;
            }
            if unassigned == 1 {
                let variable = last.unsigned_abs() as usize;
                let value = if last > 0 { 1 } else { -1 };
                if values[variable] == -value {
                    return true;
                }
                if values[variable] == 0 {
                    values[variable] = value;
                    changed = true;
                }
            }
        }

        if !changed {
            return false;
        }
    }
}

fn is_rup(db: &[Vec<i64>], clause: &[i64], vars: usize) -> bool {
    let assumptions: Vec<i64> = clause.iter().map(|literal| -*literal).collect();
    unit_propagates_unsat(db, &assumptions, vars)
}

fn is_rat(db: &[Vec<i64>], clause: &[i64], vars: usize) -> bool {
    let Some(&pivot) = clause.first() else {
        return is_rup(db, clause, vars);
    };

    for other in db {
        if is_tautology(other) || !other.contains(&-pivot) {
            continue;
        }

        let mut resolvent: Vec<i64> = clause
            .iter()
            .copied()
            .filter(|literal| *literal != pivot)
            .collect();
        resolvent.extend(other.iter().copied().filter(|literal| *literal != -pivot));

        let set: BTreeSet<i64> = resolvent.iter().copied().collect();
        if resolvent.iter().any(|literal| set.contains(&-*literal)) {
            continue;
        }
        if !is_rup(db, &resolvent, vars) {
            return false;
        }
    }

    true
}

fn same_clause(left: &[i64], right: &[i64]) -> bool {
    let left: BTreeSet<i64> = left.iter().copied().collect();
    let right: BTreeSet<i64> = right.iter().copied().collect();
    left == right
}

/// A syntactically decoded DRAT record. This type represents parser output only;
/// it does not certify that an addition is RUP/RAT or that a deletion is effective.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "PascalCase")]
pub enum DratRecordKind {
    Add,
    Delete,
}

/// One typed record from the bounded text-DRAT grammar, retaining its source line.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct DratRecord {
    pub kind: DratRecordKind,
    pub clause: Vec<i64>,
    pub line: usize,
}

fn tokenize_drat(proof_text: &str) -> Vec<(&str, usize)> {
    let mut tokens = Vec::new();
    for (index, raw) in proof_text.lines().enumerate() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('c') {
            continue;
        }
        for token in line.split_whitespace() {
            tokens.push((token, index + 1));
        }
    }
    tokens
}

/// Decode one record from a token stream, returning the next unconsumed index.
/// This incremental boundary lets the checker stop semantic evaluation at the
/// terminal empty clause while applying the selected suffix-syntax policy.
fn decode_next_record(
    tokens: &[(&str, usize)],
    start: usize,
    vars: usize,
) -> Result<(DratRecord, usize), DratError> {
    let (first, line) = tokens
        .get(start)
        .copied()
        .ok_or_else(|| DratError("missing DRAT record".into()))?;
    let kind = if first == "d" {
        DratRecordKind::Delete
    } else {
        DratRecordKind::Add
    };
    let mut cursor = start;
    if kind == DratRecordKind::Delete {
        cursor += 1;
    }
    if cursor == tokens.len() && kind == DratRecordKind::Delete {
        return Err(DratError(format!(
            "line {line}: deletion record has no terminating zero"
        )));
    }

    let mut clause = Vec::new();
    let mut terminated = false;
    while cursor < tokens.len() {
        let (token, token_line) = tokens[cursor];
        cursor += 1;
        let literal = token
            .parse::<i64>()
            .map_err(|_| DratError(format!("line {token_line}: malformed literal {token}")))?;
        if literal == 0 {
            terminated = true;
            break;
        }
        if literal == i64::MIN || literal.unsigned_abs() > vars as u64 {
            return Err(DratError(format!(
                "line {token_line}: literal {literal} outside DIMACS variable range 1..={vars}"
            )));
        }
        if clause.contains(&literal) {
            return Err(DratError(format!(
                "line {token_line}: duplicate literal {literal}"
            )));
        }
        if literal
            .checked_neg()
            .is_some_and(|opposite| clause.contains(&opposite))
        {
            return Err(DratError(format!("line {token_line}: tautological clause")));
        }
        clause.push(literal);
    }
    if !terminated {
        return Err(DratError(format!("line {line}: missing zero terminator")));
    }

    Ok((DratRecord { kind, clause, line }, cursor))
}

/// Decode every record in a proof byte string under the bounded text-DRAT grammar.
///
/// This is a syntax/representation operation only. It does not check RUP/RAT,
/// update a clause database, or establish a complete refutation. Records retain
/// source line numbers and literal order. Whole-line comments and whitespace
/// are skipped; records may span physical lines or share a line.
pub fn decode_drat_records(proof: &[u8], vars: usize) -> Result<Vec<DratRecord>, DratError> {
    let proof_text = std::str::from_utf8(proof)
        .map_err(|error| DratError(format!("proof is not UTF-8: {error}")))?;
    let tokens = tokenize_drat(proof_text);
    let mut records = Vec::new();
    let mut cursor = 0usize;
    while cursor < tokens.len() {
        let (record, next) = decode_next_record(&tokens, cursor, vars)?;
        records.push(record);
        cursor = next;
    }
    Ok(records)
}

/// Verify DRAT proof bytes against exact DIMACS source bytes. An optional expected
/// digest prevents a proof from being replayed against a substituted source.
fn verify_drat_internal(
    dimacs: &[u8],
    proof: &[u8],
    expected_source_sha256: Option<&str>,
    allow_unexamined_suffix: bool,
) -> Result<DratReport, DratError> {
    let source_hash = digest(dimacs);
    if expected_source_sha256.is_some_and(|expected| expected != source_hash) {
        return Err(DratError("source DIMACS SHA-256 mismatch".into()));
    }

    let text = std::str::from_utf8(dimacs)
        .map_err(|error| DratError(format!("DIMACS is not UTF-8: {error}")))?;
    let formula = crate::parse_dimacs(text).map_err(|error| DratError(error.to_string()))?;
    if !crate::is_well_formed(&formula) {
        return Err(DratError("ill-formed DIMACS formula".into()));
    }

    let vars = formula.variable_count;
    let mut db: Vec<Vec<i64>> = Vec::with_capacity(formula.clauses.len());
    for (clause_index, clause) in formula.clauses.iter().enumerate() {
        let mut encoded = Vec::with_capacity(clause.len());
        for literal in clause {
            let variable = literal.variable_index + 1;
            let value = if literal.positive {
                variable as i64
            } else {
                -(variable as i64)
            };
            if encoded.contains(&value) {
                return Err(DratError(format!(
                    "DIMACS clause {} contains duplicate literal {value}",
                    clause_index + 1
                )));
            }
            if encoded.contains(&-value) {
                return Err(DratError(format!(
                    "DIMACS clause {} is tautological",
                    clause_index + 1
                )));
            }
            encoded.push(value);
        }
        db.push(encoded);
    }

    let proof_text = std::str::from_utf8(proof)
        .map_err(|error| DratError(format!("proof is not UTF-8: {error}")))?;
    let mut additions = 0usize;
    let mut deletions = 0usize;
    let mut ignored_deletions = 0usize;
    let mut ignored_unit_deletions = 0usize;
    let mut final_empty = false;

    // Decode one record at a time so terminal-empty suffix policy is unchanged.
    let tokens = tokenize_drat(proof_text);
    let mut cursor = 0usize;
    while cursor < tokens.len() {
        let line_no = tokens[cursor].1;
        if final_empty {
            if allow_unexamined_suffix {
                break;
            }
            // The strict IMIA profile ignores suffix semantics but still validates
            // complete syntax. This is intentionally stricter than the pinned
            // DRAT-trim parser, which may accept an unterminated numeric suffix.
            let (_, next_cursor) = decode_next_record(&tokens, cursor, vars)?;
            cursor = next_cursor;
            continue;
        }
        let (record, next_cursor) = decode_next_record(&tokens, cursor, vars)?;
        cursor = next_cursor;
        let deletion = record.kind == DratRecordKind::Delete;
        let clause = record.clause;

        if deletion {
            if let Some(position) = db
                .iter()
                .position(|existing| same_clause(existing, &clause))
            {
                // The selected DRAT-trim profile ignores deletion of a present
                // unit clause, but counts absent deletions separately.
                if clause.len() == 1 {
                    ignored_unit_deletions += 1;
                } else {
                    // The formula is a multiset: remove exactly one matching occurrence.
                    db.remove(position);
                    deletions += 1;
                }
            } else {
                ignored_deletions += 1;
            }
        } else {
            if !is_rup(&db, &clause, vars) && !is_rat(&db, &clause, vars) {
                return Err(DratError(format!(
                    "line {line_no}: addition is neither RUP nor RAT"
                )));
            }
            final_empty = clause.is_empty();
            db.push(clause);
            additions += 1;
        }
    }

    if !final_empty {
        return Err(DratError(
            "incomplete DRAT proof: final empty clause not derived".into(),
        ));
    }

    Ok(DratReport {
        status: "verified_unsat_certificate",
        source_dimacs_sha256: source_hash,
        proof_sha256: digest(proof),
        additions,
        deletions,
        ignored_deletions,
        ignored_unit_deletions,
        final_empty_clause: true,
    })
}

/// Strict DRAT verification. Records after the first terminal empty clause are
/// syntax-validated but have no further RUP/RAT evaluation or database effect.
/// Use `verify_drat_adjudicated` when suffix-bearing traces must remain inconclusive.
pub fn verify_drat(
    dimacs: &[u8],
    proof: &[u8],
    expected_source_sha256: Option<&str>,
) -> Result<DratReport, DratError> {
    verify_drat_internal(dimacs, proof, expected_source_sha256, false)
}

/// Parser-boundary facts retained for higher-level completion adjudication.
///
/// The low-level checker intentionally stops semantic evaluation at the first
/// accepted empty clause. This trace records whether any non-comment tokens
/// remain after that boundary without parsing or evaluating those suffix tokens.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct DratTrace {
    pub profile_id: String,
    pub grammar_version: String,
    pub proof_sha256: String,
    pub parsed_operation_count: usize,
    pub terminal_empty_clause_index: usize,
    pub unexamined_suffix_token_count: usize,
}

/// Combined low-level checker result and typed promotion decision.
///
/// Consumers that need to decide whether a complete UNSAT refutation may be
/// promoted should use this report rather than relying on DratReport.status
/// alone. A suffix-bearing proof can pass the legacy bounded byte checker while
/// remaining Inconclusive at this higher assurance boundary.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct AdjudicatedDratReport {
    pub checker_report: DratReport,
    pub trace: DratTrace,
    pub adjudication: Adjudication,
}

/// Find the first empty addition and count raw semantic tokens after it.
///
/// This is deliberately a boundary scanner, not a second DRAT parser: before
/// the terminal empty clause the authoritative verify_drat parser validates
/// the complete records; after it, tokens are counted but never interpreted.
fn terminal_empty_boundary(proof: &[u8]) -> Result<Option<(usize, usize)>, DratError> {
    let proof_text = std::str::from_utf8(proof)
        .map_err(|error| DratError(format!("proof is not UTF-8: {error}")))?;
    let mut tokens = Vec::new();
    for raw in proof_text.lines() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('c') {
            continue;
        }
        for token in line.split_whitespace() {
            tokens.push(token);
        }
    }

    let mut cursor = 0usize;
    let mut operation_index = 0usize;
    while cursor < tokens.len() {
        let deletion = tokens[cursor] == "d";
        if deletion {
            cursor += 1;
            if cursor == tokens.len() {
                return Ok(None);
            }
        }

        let mut literal_count = 0usize;
        let mut terminated = false;
        while cursor < tokens.len() {
            let token = tokens[cursor];
            cursor += 1;
            if token == "0" {
                terminated = true;
                break;
            }
            literal_count += 1;
        }
        if !terminated {
            return Ok(None);
        }
        if !deletion && literal_count == 0 {
            return Ok(Some((operation_index, tokens.len() - cursor)));
        }
        operation_index = operation_index
            .checked_add(1)
            .ok_or_else(|| DratError("DRAT operation count overflow".into()))?;
    }
    Ok(None)
}

/// Verify DRAT bytes and apply the typed completion-promotion boundary.
///
/// The legacy verify_drat API and its stop-at-empty semantics remain unchanged.
/// This additive API reports Inconclusive when any semantic token remains after
/// the first accepted empty-clause addition; suffix bytes are not evaluated.
pub fn verify_drat_adjudicated(
    dimacs: &[u8],
    proof: &[u8],
    expected_source_sha256: Option<&str>,
) -> Result<AdjudicatedDratReport, DratError> {
    let started = Instant::now();
    let checker_report = verify_drat_internal(dimacs, proof, expected_source_sha256, true)?;
    let (terminal_empty_clause_index, unexamined_suffix_token_count) =
        terminal_empty_boundary(proof)?.ok_or_else(|| {
            DratError("accepted DRAT report has no discoverable terminal empty clause".into())
        })?;
    let parsed_operation_count = terminal_empty_clause_index
        .checked_add(1)
        .ok_or_else(|| DratError("DRAT operation count overflow".into()))?;
    let trace = DratTrace {
        profile_id: "imia-text-drat-bounded-v1".into(),
        grammar_version: "whitespace-token-records-v1".into(),
        proof_sha256: checker_report.proof_sha256.clone(),
        parsed_operation_count,
        terminal_empty_clause_index,
        unexamined_suffix_token_count,
    };

    let interpretation = if unexamined_suffix_token_count == 0 {
        Interpretation::Parsed {
            profile_id: trace.profile_id.clone(),
            grammar_version: trace.grammar_version.clone(),
            parsed_object_digest: trace.proof_sha256.clone(),
            operation_count: parsed_operation_count,
        }
    } else {
        Interpretation::ParsedPrefixWithUnexaminedSuffix {
            profile_id: trace.profile_id.clone(),
            grammar_version: trace.grammar_version.clone(),
            parsed_object_digest: trace.proof_sha256.clone(),
            parsed_operation_count,
            suffix_token_count: unexamined_suffix_token_count,
        }
    };
    let derivation = Derivation::ValidPrefix {
        operations_evaluated: parsed_operation_count,
    };
    let completion = Completion::TerminalEmptyClause {
        operation_index: terminal_empty_clause_index,
    };
    let execution = Execution::Finished {
        exit_code: 0,
        duration_ms: started.elapsed().as_millis().min(u64::MAX as u128) as u64,
    };
    let adjudication = adjudicate(&interpretation, &derivation, &completion, &execution);

    // Defense in depth: a suffix must never be promoted even if the state
    // model is later changed incorrectly.
    if unexamined_suffix_token_count > 0
        && adjudication.outcome == ProofOutcome::ValidCompleteRefutation
    {
        return Err(DratError(
            "unsafe adjudication: unexamined suffix was promoted as complete".into(),
        ));
    }

    Ok(AdjudicatedDratReport {
        checker_report,
        trace,
        adjudication,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const UNSAT: &[u8] = b"p cnf 1 2\n1 0\n-1 0\n";
    const PROOF: &[u8] = b"0\n";

    #[test]
    fn typed_decoder_preserves_record_order_literals_and_source_lines() {
        let records = decode_drat_records(b"c header comment\r\n1\n2 0 d 2 1 0\n0\n", 2).unwrap();
        assert_eq!(
            records,
            vec![
                DratRecord {
                    kind: DratRecordKind::Add,
                    clause: vec![1, 2],
                    line: 2,
                },
                DratRecord {
                    kind: DratRecordKind::Delete,
                    clause: vec![2, 1],
                    line: 3,
                },
                DratRecord {
                    kind: DratRecordKind::Add,
                    clause: vec![],
                    line: 4,
                },
            ]
        );
    }

    #[test]
    fn typed_decoder_rejects_invalid_utf8_ranges_duplicates_tautologies_and_truncation() {
        assert!(decode_drat_records(&[0xff], 2)
            .unwrap_err()
            .0
            .contains("not UTF-8"));
        assert!(decode_drat_records(b"3 0", 2)
            .unwrap_err()
            .0
            .contains("variable range"));
        assert!(decode_drat_records(b"-3 0", 2)
            .unwrap_err()
            .0
            .contains("variable range"));
        assert!(verify_drat(UNSAT, b"-2 0\n0\n", None).is_err());
        assert!(decode_drat_records(b"-9223372036854775808 0", usize::MAX)
            .unwrap_err()
            .0
            .contains("variable range"));
        assert!(decode_drat_records(b"1 1 0", 2)
            .unwrap_err()
            .0
            .contains("duplicate literal"));
        assert!(decode_drat_records(b"1 -1 0", 2)
            .unwrap_err()
            .0
            .contains("tautological"));
        assert!(decode_drat_records(b"d", 2)
            .unwrap_err()
            .0
            .contains("no terminating zero"));
        assert!(decode_drat_records(b"1", 2)
            .unwrap_err()
            .0
            .contains("missing zero terminator"));
    }

    #[test]
    fn typed_decoder_and_strict_checker_validate_terminal_suffix_syntax() {
        let malformed = b"0\nnot-a-record\n";
        assert!(decode_drat_records(malformed, 1).is_err());
        assert!(verify_drat(UNSAT, malformed, None).is_err());

        // A syntactically complete suffix is ignored semantically after the
        // terminal empty clause, as required by the selected text-DRAT profile.
        assert!(verify_drat(UNSAT, b"0\n1 0\nd 1 0\n", None).is_ok());

        // The adjudicated API remains conservative: it records the suffix as
        // unexamined and does not promote it to a complete parsed trace.
        let adjudicated = verify_drat_adjudicated(UNSAT, malformed, None).unwrap();
        assert_eq!(adjudicated.trace.unexamined_suffix_token_count, 1);
    }

    #[test]
    fn accepts_rup_empty_clause_and_binds_source() {
        let hash = digest(UNSAT);
        let report = verify_drat(UNSAT, PROOF, Some(&hash)).unwrap();
        assert!(report.final_empty_clause);
        assert_eq!(report.status, "verified_unsat_certificate");
    }

    #[test]
    fn rejects_source_substitution() {
        assert!(verify_drat(b"p cnf 1 1\n1 0\n", PROOF, Some(&digest(UNSAT))).is_err());
    }

    #[test]
    fn rejects_invalid_addition() {
        assert!(verify_drat(b"p cnf 2 1\n-1 2 0\n", b"1 0\n0\n", None).is_err());
    }

    #[test]
    fn ignores_deletion_of_absent_clause() {
        // Variable 2 is within the declared DIMACS range but absent from the database.
        let cnf = b"p cnf 2 2\n1 0\n-1 0\n";
        let report = verify_drat(cnf, b"d 2 0\n0\n", None).unwrap();
        assert_eq!(report.ignored_deletions, 1);
        assert_eq!(report.deletions, 0);
    }

    #[test]
    fn ignores_unit_clause_deletion_like_pinned_drat_trim_profile() {
        let cnf = b"p cnf 1 2\n1 0\n-1 0\n";
        let report = verify_drat(cnf, b"d 1 0\n0\n", None).unwrap();
        assert_eq!(report.ignored_unit_deletions, 1);
        assert_eq!(report.ignored_deletions, 0);
        assert_eq!(report.deletions, 0);
        assert!(report.final_empty_clause);
    }

    #[test]
    fn absent_unit_deletion_is_counted_as_absent_not_ignored_unit() {
        let cnf = b"p cnf 2 2\n1 0\n-1 0\n";
        let report = verify_drat(cnf, b"d 2 0\n0\n", None).unwrap();
        assert_eq!(report.ignored_deletions, 1);
        assert_eq!(report.ignored_unit_deletions, 0);
        assert_eq!(report.deletions, 0);
    }

    #[test]
    fn deletion_removes_exactly_one_duplicate_non_unit_clause() {
        let cnf = b"p cnf 2 4\n1 2 0\n1 2 0\n-1 0\n-2 0\n";
        let once = verify_drat(cnf, b"d 1 2 0\n1 0\n-1 0\n0\n", None).unwrap();
        assert_eq!(once.deletions, 1);
        assert!(once.final_empty_clause);
        assert!(verify_drat(cnf, b"d 1 2 0\nd 2 1 0\n0\n", None).is_err());
    }

    #[test]
    fn accepts_deletion_with_different_literal_order() {
        let cnf = b"p cnf 3 4\n1 2 0\n1 0\n-1 0\n2 3 0\n";
        let proof = b"d 2 1 0\n0\n";
        assert!(verify_drat(cnf, proof, None).is_ok());
    }

    #[test]
    fn accepts_rup_and_rat_additions() {
        let db = vec![vec![-1, 2], vec![2]];
        assert!(!is_rup(&db, &[1, 3], 3));
        assert!(is_rat(&db, &[1, 3], 3));

        let db_without_unit = vec![vec![-1, 2]];
        assert!(!is_rat(&db_without_unit, &[1, 3], 3));
    }

    #[test]
    fn rejects_tautological_duplicate_and_malformed_proof_clauses() {
        assert!(verify_drat(UNSAT, b"1 -1 0\n0\n", None).is_err());
        assert!(verify_drat(UNSAT, b"1 1 0\n0\n", None).is_err());
        assert!(verify_drat(UNSAT, b"1 invalid 0\n0\n", None).is_err());
    }

    #[test]
    fn rejects_malformed_and_incomplete_proofs() {
        assert!(verify_drat(UNSAT, b"1 x 0\n", None).is_err());
        assert!(verify_drat(UNSAT, b"1 0\n", None).is_err());
    }

    #[test]
    fn accepts_deletion_and_then_final_empty_clause() {
        let cnf = b"p cnf 2 3\n1 0\n-1 0\n2 0\n";
        let proof = b"d 2 0\n0\n";
        assert!(verify_drat(cnf, proof, None).is_ok());
    }

    #[test]
    fn accepted_rup_and_rat_additions_preserve_small_formula_satisfiability() {
        fn satisfiable(db: &[Vec<i64>], vars: usize) -> bool {
            (0..(1usize << vars)).any(|assignment| {
                db.iter().all(|clause| {
                    clause.iter().any(|literal| {
                        let variable = literal.unsigned_abs() as usize - 1;
                        let value = (assignment & (1usize << variable)) != 0;
                        if *literal > 0 {
                            value
                        } else {
                            !value
                        }
                    })
                })
            })
        }

        // Generate every clause containing at most one polarity of each of
        // two variables, including the empty clause.
        let choices = [0i64, 1, -1, 2, -2];
        let mut clauses = Vec::new();
        for first in choices {
            for second in choices {
                let mut clause = Vec::new();
                if first != 0 {
                    clause.push(first);
                }
                if second != 0 {
                    clause.push(second);
                }
                clauses.push(clause);
            }
        }

        // Exhaustively test all databases of up to two clauses and every
        // candidate addition. The truth-table oracle is separate from the
        // unit-propagation implementation used by RUP/RAT checking.
        for i in 0..clauses.len() {
            for j in i..clauses.len() {
                let db = vec![clauses[i].clone(), clauses[j].clone()];
                let before = satisfiable(&db, 2);
                for candidate in &clauses {
                    if is_rup(&db, candidate, 2) || is_rat(&db, candidate, 2) {
                        let mut extended = db.clone();
                        extended.push(candidate.clone());
                        assert_eq!(
                            satisfiable(&extended, 2),
                            before,
                            "accepted addition {candidate:?} changed satisfiability of {db:?}"
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn ignores_well_formed_suffix_records_but_rejects_malformed_or_truncated_suffixes() {
        assert!(verify_drat(UNSAT, b"0\n1 0\n", None).is_ok());
        assert!(verify_drat(UNSAT, b"0\nd 1 0\n", None).is_ok());
        assert!(verify_drat(UNSAT, b"0 1 0\n", None).is_ok());
        assert!(verify_drat(UNSAT, b"0\n c trailing comment\n", None).is_ok());

        let malformed_suffix = verify_drat(UNSAT, b"0\n1 invalid 0\n", None).unwrap_err();
        assert!(malformed_suffix.0.contains("malformed literal"));
        let truncated_suffix = verify_drat(UNSAT, b"0\n1\n", None).unwrap_err();
        assert!(truncated_suffix.0.contains("missing zero terminator"));
    }

    #[test]
    fn permits_only_whitespace_and_whole_line_comments_after_completion() {
        let proof = b"0\n\n  c trailing explanatory comment\n\t\r\n";
        let report = verify_drat(UNSAT, proof, None).unwrap();
        assert!(report.final_empty_clause);
        assert_eq!(report.additions, 1);
    }

    #[test]
    fn allows_whitespace_and_whole_line_comments_after_terminal_empty_clause() {
        for proof in [
            &b"0\n\n"[..],
            &b"0\n  \n\t\n"[..],
            &b"0\nc trailing comment\n\n c another comment\n"[..],
        ] {
            assert!(verify_drat(UNSAT, proof, None).is_ok());
        }
    }

    #[test]
    fn parses_multiline_and_multiple_records_per_line() {
        let cnf = b"p cnf 2 3\n1 0\n-1 0\n2 0\n";
        // The first addition spans two physical lines; the following empty-clause
        // addition is parsed from the same whitespace-delimited token stream.
        assert!(verify_drat(cnf, b"1\n0\n0\n", None).is_ok());
        assert!(verify_drat(cnf, b"c comment\r\n0\r\n", None).is_ok());
        assert!(verify_drat(cnf, b"d 2 0 0\n", None).is_ok());
    }

    #[test]
    fn rejects_truncated_multiline_record() {
        let cnf = b"p cnf 1 2\n1 0\n-1 0\n";
        assert!(verify_drat(cnf, b"1\n", None).is_err());
    }

    #[test]
    fn deleting_duplicate_source_clause_preserves_multiplicity_and_core_soundness() {
        // The four clauses cover every assignment to variables 1 and 2.
        // One duplicate remains after the first deletion; deleting both copies
        // makes the formula satisfiable, so the terminal empty clause must fail.
        let cnf = b"p cnf 2 5\n1 2 0\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n";

        let once = verify_drat(cnf, b"d 1 2 0\n1 0\n-1 0\n0\n", None).unwrap();
        assert_eq!(once.deletions, 1);
        assert_eq!(once.ignored_deletions, 0);

        let twice = verify_drat(cnf, b"d 1 2 0\nd 1 2 0\n0\n", None);
        assert!(
            twice.is_err(),
            "removing both copies must invalidate the empty clause"
        );
    }

    #[test]
    fn absent_duplicate_deletion_is_counted_without_trivial_unsat_shortcut() {
        // A second independent non-unit-propagation UNSAT core keeps the proof
        // verifiable after both copies in the first core have been deleted.
        let cnf =
            b"p cnf 4 9\n1 2 0\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n3 4 0\n3 -4 0\n-3 4 0\n-3 -4 0\n";
        let proof = b"d 1 2 0\nd 1 2 0\nd 1 2 0\n3 0\n-3 0\n0\n";

        let result = verify_drat(cnf, proof, None).unwrap();
        assert_eq!(result.deletions, 2);
        assert_eq!(result.ignored_deletions, 1);
    }

    #[test]
    fn source_unit_deletion_is_ignored_on_a_nontrivial_core() {
        let cnf = b"p cnf 3 5\n1 0\n-1 2 3 0\n-1 2 -3 0\n-1 -2 3 0\n-1 -2 -3 0\n";
        let proof = b"d 1 0\n1 0\n2 0\n-2 0\n0\n";

        let result = verify_drat(cnf, proof, None).unwrap();
        assert_eq!(result.ignored_unit_deletions, 1);
        assert_eq!(result.ignored_deletions, 0);
        assert_eq!(result.deletions, 0);
    }
}

#[cfg(test)]
mod adjudicated_suffix_tests {
    use super::*;
    use crate::drat_adjudication::ProofOutcome;

    const UNSAT: &[u8] = b"p cnf 1 2\n1 0\n-1 0\n";

    #[test]
    fn strict_api_validates_suffix_but_adjudicated_api_withholds_promotion() {
        let proof = b"0\n1 0\n";
        let strict = verify_drat(UNSAT, proof, None).unwrap();
        assert!(strict.final_empty_clause);

        let report = verify_drat_adjudicated(UNSAT, proof, None).unwrap();
        assert_eq!(report.adjudication.outcome, ProofOutcome::Inconclusive);
        assert_eq!(report.trace.terminal_empty_clause_index, 0);
        assert_eq!(report.trace.unexamined_suffix_token_count, 2);
        assert!(report
            .adjudication
            .diagnostics
            .iter()
            .any(|message| { message.contains("unexamined semantic suffix") }));
    }

    #[test]
    fn malformed_suffix_is_counted_without_being_interpreted() {
        let report = verify_drat_adjudicated(UNSAT, b"0\nnot-a-record", None).unwrap();
        assert_eq!(report.adjudication.outcome, ProofOutcome::Inconclusive);
        assert_eq!(report.trace.unexamined_suffix_token_count, 1);
    }

    #[test]
    fn comments_and_whitespace_after_empty_clause_do_not_form_a_suffix() {
        let proof = b"0\n\n c trailing comment\n  \t\n";
        let report = verify_drat_adjudicated(UNSAT, proof, None).unwrap();
        assert_eq!(
            report.adjudication.outcome,
            ProofOutcome::ValidCompleteRefutation
        );
        assert_eq!(report.trace.unexamined_suffix_token_count, 0);
    }

    #[test]
    fn clean_terminal_empty_clause_is_promoted_only_by_adjudicated_api() {
        let report = verify_drat_adjudicated(UNSAT, b"0\n", None).unwrap();
        assert_eq!(
            report.adjudication.outcome,
            ProofOutcome::ValidCompleteRefutation
        );
        assert_eq!(report.trace.parsed_operation_count, 1);
        assert_eq!(report.trace.terminal_empty_clause_index, 0);
    }
}
