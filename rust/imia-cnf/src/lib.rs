//! Executable companion to IMIA's Lean CNF serialization and certificate model.
//!
//! The bit-level format intentionally mirrors:
//! - `encodeUnaryNat n = n` true bits followed by false;
//! - literal = unary variable index + polarity bit;
//! - clause = unary literal count + encoded literals;
//! - formula = unary variable count + unary clause count + encoded clauses.
//!
//! This crate provides executable behavior. The Lean development remains the
//! source of machine-checked mathematical claims; this crate does not itself
//! prove asymptotic runtime bounds or P vs NP results.

pub mod drat;
pub mod drat_adjudication;
pub mod e25;
#[cfg(target_os = "linux")]
pub mod e25_isolation;
pub mod e25_runner;
pub mod e25_status;
pub mod eventuality;
pub mod eventuality_journal;
pub mod experiment;
pub mod formal_integration_eventuality;
pub mod sat_witness_eventuality;
pub mod solver_eventuality;
pub mod solver_output;
pub mod unsat_certificate_eventuality;

/// A CNF literal. `positive = true` denotes x_i; false denotes ¬x_i.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Literal {
    pub variable_index: usize,
    pub positive: bool,
}

/// A clause is a finite disjunction of literals.
pub type Clause = Vec<Literal>;

/// A CNF formula with an explicit declared variable count.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Formula {
    pub variable_count: usize,
    pub clauses: Vec<Clause>,
}

/// Errors returned by total, non-panicking decoders.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum DecodeError {
    MissingUnaryDelimiter,
    MissingLiteralPolarity,
    InsufficientClausePayload {
        declared: usize,
        available_minimum: usize,
    },
    InsufficientFormulaPayload {
        declared: usize,
    },
    TrailingBits,
    /// A decoded literal refers to a variable outside the declared range.
    VariableIndexOutOfRange {
        variable_index: usize,
        variable_count: usize,
    },
    LengthOverflow,
}

/// Encode n as n true bits followed by one false delimiter.
pub fn encode_unary_nat(n: usize) -> Vec<bool> {
    let mut bits = vec![true; n];
    bits.push(false);
    bits
}

/// Decode a unary prefix and return its value and unconsumed suffix.
/// The function never panics; a missing delimiter is an explicit error.
pub fn decode_unary_nat_prefix(bits: &[bool]) -> Result<(usize, &[bool]), DecodeError> {
    let delimiter = bits
        .iter()
        .position(|bit| !*bit)
        .ok_or(DecodeError::MissingUnaryDelimiter)?;
    Ok((delimiter, &bits[delimiter + 1..]))
}

pub fn encode_literal(literal: &Literal) -> Vec<bool> {
    let mut bits = encode_unary_nat(literal.variable_index);
    bits.push(literal.positive);
    bits
}

pub fn decode_literal_prefix(bits: &[bool]) -> Result<(Literal, &[bool]), DecodeError> {
    let (variable_index, suffix) = decode_unary_nat_prefix(bits)?;
    let (&positive, rest) = suffix
        .split_first()
        .ok_or(DecodeError::MissingLiteralPolarity)?;
    Ok((
        Literal {
            variable_index,
            positive,
        },
        rest,
    ))
}

pub fn encode_clause(clause: &Clause) -> Vec<bool> {
    let mut bits = encode_unary_nat(clause.len());
    for literal in clause {
        bits.extend(encode_literal(literal));
    }
    bits
}

pub fn decode_clause_prefix(bits: &[bool]) -> Result<(Clause, &[bool]), DecodeError> {
    let (declared, mut rest) = decode_unary_nat_prefix(bits)?;
    // Each literal needs at least a unary delimiter and a polarity bit.
    let minimum = declared.checked_mul(2).ok_or(DecodeError::LengthOverflow)?;
    if rest.len() < minimum {
        return Err(DecodeError::InsufficientClausePayload {
            declared,
            available_minimum: rest.len() / 2,
        });
    }
    let mut clause = Vec::with_capacity(declared);
    for _ in 0..declared {
        let (literal, suffix) = decode_literal_prefix(rest)?;
        clause.push(literal);
        rest = suffix;
    }
    Ok((clause, rest))
}

pub fn encode_formula(formula: &Formula) -> Vec<bool> {
    let mut bits = encode_unary_nat(formula.variable_count);
    bits.extend(encode_unary_nat(formula.clauses.len()));
    for clause in &formula.clauses {
        bits.extend(encode_clause(clause));
    }
    bits
}

/// Decode a formula prefix, preserving any suffix after the formula.
pub fn decode_formula_prefix(bits: &[bool]) -> Result<(Formula, &[bool]), DecodeError> {
    let (variable_count, rest) = decode_unary_nat_prefix(bits)?;
    let (clause_count, mut rest) = decode_unary_nat_prefix(rest)?;
    // Every clause requires at least its unary count delimiter.
    if rest.len() < clause_count {
        return Err(DecodeError::InsufficientFormulaPayload {
            declared: clause_count,
        });
    }
    let mut clauses = Vec::with_capacity(clause_count);
    for _ in 0..clause_count {
        let (clause, suffix) = decode_clause_prefix(rest)?;
        clauses.push(clause);
        rest = suffix;
    }
    Ok((
        Formula {
            variable_count,
            clauses,
        },
        rest,
    ))
}

/// Decode exactly one formula and reject any trailing bits.
pub fn decode_formula(bits: &[bool]) -> Result<Formula, DecodeError> {
    let (formula, suffix) = decode_formula_prefix(bits)?;
    if !suffix.is_empty() {
        return Err(DecodeError::TrailingBits);
    }
    Ok(formula)
}

/// Decode exactly one formula and require every literal index to be in range.
///
/// This is the validated boundary corresponding to Lean's
/// `decodeCNFFormula`, which rejects out-of-range variable indices. The
/// existing `decode_formula` remains syntax-only for API compatibility.
pub fn decode_formula_well_formed(bits: &[bool]) -> Result<Formula, DecodeError> {
    let formula = decode_formula(bits)?;
    if let Some(literal) = formula
        .clauses
        .iter()
        .flatten()
        .find(|literal| literal.variable_index >= formula.variable_count)
    {
        return Err(DecodeError::VariableIndexOutOfRange {
            variable_index: literal.variable_index,
            variable_count: formula.variable_count,
        });
    }
    Ok(formula)
}

/// Evaluate a literal using the same out-of-range default as the Lean model.
/// Well-formed formulas never rely on this default.
pub fn eval_literal(assignment: &[bool], literal: &Literal) -> bool {
    let value = assignment
        .get(literal.variable_index)
        .copied()
        .unwrap_or(false);
    if literal.positive {
        value
    } else {
        !value
    }
}

pub fn eval_clause(assignment: &[bool], clause: &Clause) -> bool {
    clause
        .iter()
        .any(|literal| eval_literal(assignment, literal))
}

/// Empty conjunction (the empty formula) evaluates to true.
pub fn eval_formula(formula: &Formula, assignment: &[bool]) -> bool {
    formula
        .clauses
        .iter()
        .all(|clause| eval_clause(assignment, clause))
}

pub fn is_well_formed(formula: &Formula) -> bool {
    formula
        .clauses
        .iter()
        .flatten()
        .all(|literal| literal.variable_index < formula.variable_count)
}

/// Accept exactly assignments of the declared length that satisfy the formula.
pub fn verify_assignment(formula: &Formula, assignment: &[bool]) -> bool {
    assignment.len() == formula.variable_count && eval_formula(formula, assignment)
}

/// Verify a certificate against the canonical binary SAT language encoding.
/// Malformed, non-canonical, or out-of-range formula encodings are rejected.
/// The assignment must contain exactly one bit per declared variable.
pub fn verify_sat_bin(bits: &[bool], assignment: &[bool]) -> bool {
    match decode_formula_well_formed(bits) {
        Ok(formula) => verify_assignment(&formula, assignment),
        Err(_) => false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn lit(variable_index: usize, positive: bool) -> Literal {
        Literal {
            variable_index,
            positive,
        }
    }

    #[test]
    fn unary_round_trip_and_suffix_preservation() {
        for n in 0..64 {
            let mut bits = encode_unary_nat(n);
            bits.extend([true, false]);
            let (decoded, suffix) = decode_unary_nat_prefix(&bits).unwrap();
            assert_eq!(decoded, n);
            assert_eq!(suffix, &[true, false]);
        }
    }

    #[test]
    fn unary_without_delimiter_is_rejected() {
        assert_eq!(
            decode_unary_nat_prefix(&[true, true]),
            Err(DecodeError::MissingUnaryDelimiter)
        );
        assert_eq!(
            decode_unary_nat_prefix(&[]),
            Err(DecodeError::MissingUnaryDelimiter)
        );
    }

    #[test]
    fn literal_clause_and_formula_round_trip() {
        let formula = Formula {
            variable_count: 3,
            clauses: vec![vec![lit(0, true), lit(2, false)], vec![lit(1, true)]],
        };
        let encoded = encode_formula(&formula);
        assert_eq!(decode_formula(&encoded), Ok(formula));
    }

    #[test]
    fn validated_decoder_rejects_out_of_range_indices_without_changing_syntax_decoder() {
        // variable_count=0, one clause, one positive literal at index 0.
        let malformed = [false, true, false, true, false, false, true];
        let parsed = decode_formula(&malformed).expect("syntax-only parser accepts structure");
        assert!(!is_well_formed(&parsed));
        assert_eq!(
            decode_formula_well_formed(&malformed),
            Err(DecodeError::VariableIndexOutOfRange {
                variable_index: 0,
                variable_count: 0,
            })
        );
    }

    #[test]
    fn validated_decoder_accepts_well_formed_empty_and_nonempty_formulas() {
        let empty = Formula {
            variable_count: 0,
            clauses: vec![],
        };
        let unit = Formula {
            variable_count: 1,
            clauses: vec![vec![lit(0, true)]],
        };
        assert_eq!(
            decode_formula_well_formed(&encode_formula(&empty)),
            Ok(empty)
        );
        assert_eq!(decode_formula_well_formed(&encode_formula(&unit)), Ok(unit));
    }

    #[test]
    fn validated_decoder_preserves_truncation_and_trailing_bit_errors() {
        let valid = encode_formula(&Formula {
            variable_count: 1,
            clauses: vec![vec![lit(0, true)]],
        });
        assert!(decode_formula_well_formed(&valid[..valid.len() - 1]).is_err());
        let mut suffixed = valid;
        suffixed.push(false);
        assert_eq!(
            decode_formula_well_formed(&suffixed),
            Err(DecodeError::TrailingBits)
        );
    }

    #[test]
    fn prefix_decoder_preserves_following_data() {
        let formula = Formula {
            variable_count: 0,
            clauses: vec![],
        };
        let mut bits = encode_formula(&formula);
        bits.extend([true, false]);
        let (decoded, suffix) = decode_formula_prefix(&bits).unwrap();
        assert_eq!(decoded, formula);
        assert_eq!(suffix, &[true, false]);
        assert_eq!(decode_formula(&bits), Err(DecodeError::TrailingBits));
    }

    #[test]
    fn empty_formula_is_true_and_empty_clause_is_false() {
        let empty_formula = Formula {
            variable_count: 0,
            clauses: vec![],
        };
        assert!(verify_assignment(&empty_formula, &[]));
        let contradiction = Formula {
            variable_count: 0,
            clauses: vec![vec![]],
        };
        assert!(!verify_assignment(&contradiction, &[]));
    }

    #[test]
    fn assignment_checker_enforces_length_and_clause_truth() {
        let formula = Formula {
            variable_count: 2,
            clauses: vec![vec![lit(0, true), lit(1, false)], vec![lit(1, true)]],
        };
        assert!(is_well_formed(&formula));
        assert!(verify_assignment(&formula, &[true, true]));
        assert!(!verify_assignment(&formula, &[true]));
        assert!(!verify_assignment(&formula, &[false, false]));
    }

    #[test]
    fn sat_bin_verifier_accepts_only_canonical_well_formed_satisfying_pairs() {
        let formula = Formula {
            variable_count: 2,
            clauses: vec![vec![lit(0, true), lit(1, false)], vec![lit(1, true)]],
        };
        let bits = encode_formula(&formula);
        assert!(verify_sat_bin(&bits, &[true, true]));
        assert!(!verify_sat_bin(&bits, &[false, false]));
        assert!(!verify_sat_bin(&bits, &[true]));
    }

    #[test]
    fn sat_bin_verifier_fails_closed_on_malformed_encodings() {
        assert!(!verify_sat_bin(&[], &[]));
        assert!(!verify_sat_bin(&[true], &[]));
        // Empty formula plus a trailing bit is not a canonical encoding.
        assert!(!verify_sat_bin(&[false, false, true], &[]));
        // variable_count=0 with a literal at index 0 is out of range.
        let out_of_range = [false, true, false, true, false, false, true];
        assert!(!verify_sat_bin(&out_of_range, &[]));
    }

    #[test]
    fn sat_bin_empty_formula_and_empty_clause_have_distinct_semantics() {
        assert!(verify_sat_bin(&[false, false], &[]));
        assert!(!verify_sat_bin(&[false, true, false, false], &[]));
    }

    #[test]
    fn well_formedness_rejects_out_of_range_indices() {
        let formula = Formula {
            variable_count: 1,
            clauses: vec![vec![lit(1, true)]],
        };
        assert!(!is_well_formed(&formula));
    }

    #[test]
    fn truncated_literal_and_clause_payloads_are_rejected() {
        assert_eq!(
            decode_literal_prefix(&[false]),
            Err(DecodeError::MissingLiteralPolarity)
        );
        assert!(matches!(
            decode_clause_prefix(&[true, true, false, false]),
            Err(DecodeError::InsufficientClausePayload { .. })
        ));
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DimacsError {
    pub line: usize,
    pub message: String,
}
impl std::fmt::Display for DimacsError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "DIMACS line {}: {}", self.line, self.message)
    }
}
impl std::error::Error for DimacsError {}

/// Parse DIMACS CNF with comments, multiline clauses, and empty clauses.
pub fn parse_dimacs(input: &str) -> Result<Formula, DimacsError> {
    let mut header: Option<(usize, usize)> = None;
    let mut clauses: Vec<Clause> = Vec::new();
    let mut current: Clause = Vec::new();
    for (line_index, raw) in input.lines().enumerate() {
        let line_no = line_index + 1;
        let line = raw.trim();
        if line.is_empty() || line.starts_with('c') {
            continue;
        }
        if line.starts_with('p') {
            if header.is_some() || !clauses.is_empty() || !current.is_empty() {
                return Err(DimacsError {
                    line: line_no,
                    message: "duplicate or misplaced header".into(),
                });
            }
            let fields: Vec<_> = line.split_whitespace().collect();
            if fields.len() != 4 || fields[0] != "p" || fields[1] != "cnf" {
                return Err(DimacsError {
                    line: line_no,
                    message: "expected p cnf <variables> <clauses>".into(),
                });
            }
            let vars = fields[2].parse::<usize>().map_err(|_| DimacsError {
                line: line_no,
                message: "invalid variable count".into(),
            })?;
            let count = fields[3].parse::<usize>().map_err(|_| DimacsError {
                line: line_no,
                message: "invalid clause count".into(),
            })?;
            header = Some((vars, count));
            continue;
        }
        let (vars, expected) = header.ok_or_else(|| DimacsError {
            line: line_no,
            message: "content before problem header".into(),
        })?;
        for token in line.split_whitespace() {
            let value = token.parse::<i64>().map_err(|_| DimacsError {
                line: line_no,
                message: format!("invalid literal token {token}"),
            })?;
            if value == 0 {
                clauses.push(std::mem::take(&mut current));
                if clauses.len() > expected {
                    return Err(DimacsError {
                        line: line_no,
                        message: "more clauses than declared".into(),
                    });
                }
            } else {
                let index = value.unsigned_abs();
                if index > vars as u64 {
                    return Err(DimacsError {
                        line: line_no,
                        message: format!("literal {value} outside declared variable range"),
                    });
                }
                current.push(Literal {
                    variable_index: (index - 1) as usize,
                    positive: value > 0,
                });
            }
        }
    }
    let (variable_count, expected) = header.ok_or_else(|| DimacsError {
        line: 1,
        message: "missing problem header".into(),
    })?;
    if !current.is_empty() {
        return Err(DimacsError {
            line: input.lines().count().max(1),
            message: "last clause missing terminating zero".into(),
        });
    }
    if clauses.len() != expected {
        return Err(DimacsError {
            line: input.lines().count().max(1),
            message: format!(
                "header declares {expected} clauses but parsed {}",
                clauses.len()
            ),
        });
    }
    Ok(Formula {
        variable_count,
        clauses,
    })
}

/// Parse signed assignment literals; each declared variable must occur exactly once.
pub fn parse_assignment(input: &str, variable_count: usize) -> Result<Vec<bool>, String> {
    let text = input.trim();
    if variable_count == 0 && text.is_empty() {
        return Ok(Vec::new());
    }
    let mut values = vec![None; variable_count];
    for token in text.split(',') {
        let value = token
            .trim()
            .parse::<i64>()
            .map_err(|_| format!("invalid assignment literal {}", token.trim()))?;
        if value == 0 {
            return Err("assignment literals cannot be zero".into());
        }
        let index = value.unsigned_abs();
        if index > variable_count as u64 {
            return Err(format!("assignment literal {value} out of range"));
        }
        let slot = &mut values[(index - 1) as usize];
        if slot.is_some() {
            return Err(format!("variable {index} occurs more than once"));
        }
        *slot = Some(value > 0);
    }
    values
        .into_iter()
        .enumerate()
        .map(|(i, v)| v.ok_or_else(|| format!("variable {} is missing", i + 1)))
        .collect()
}

#[cfg(test)]
mod dimacs_tests {
    use super::*;

    #[test]
    fn parses_multiline_dimacs_and_empty_clause() {
        let f = parse_dimacs("c example\np cnf 3 2\n1 -2\n3 0\n0\n").unwrap();
        assert_eq!(f.variable_count, 3);
        assert_eq!(f.clauses.len(), 2);
        assert_eq!(f.clauses[0].len(), 3);
        assert!(f.clauses[1].is_empty());
        assert!(is_well_formed(&f));
    }

    #[test]
    fn rejects_malformed_counts_terminators_and_ranges() {
        assert!(parse_dimacs("p cnf 1 1\n1\n").is_err());
        assert!(parse_dimacs("p cnf 1 2\n1 0\n").is_err());
        assert!(parse_dimacs("p cnf 1 1\n2 0\n").is_err());
        assert!(parse_dimacs("p cnf 1 1\n-2 0\n").is_err());
    }

    #[test]
    fn parses_exact_assignment_and_checks_it() {
        let f = parse_dimacs("p cnf 2 2\n1 -2 0\n2 0\n").unwrap();
        let yes = parse_assignment("1,2", 2).unwrap();
        let no = parse_assignment("-1,-2", 2).unwrap();
        assert!(verify_assignment(&f, &yes));
        assert!(!verify_assignment(&f, &no));
        assert!(parse_assignment("1,1", 2).is_err());
        assert!(parse_assignment("1", 2).is_err());
        assert!(parse_assignment("0,1", 2).is_err());
        assert!(parse_assignment("", 0).unwrap().is_empty());
    }
}

/// Parse a fixture bit string. Empty strings are valid only for assignments.
fn parse_fixture_bits(input: &str, field: &str) -> Result<Vec<bool>, String> {
    input
        .chars()
        .enumerate()
        .map(|(index, bit)| match bit {
            '0' => Ok(false),
            '1' => Ok(true),
            _ => Err(format!(
                "{field}: invalid bit {:?} at character {}",
                bit,
                index + 1
            )),
        })
        .collect()
}

/// Verify the line-oriented fixture protocol emitted by the Lean exporter.
///
/// Protocol header: IMIA-CNF-FIXTURES-V1
/// Rows: name<TAB>formula-bits<TAB>assignment-bits<TAB>lean-expected (0 or 1)
///
/// This is a finite differential check, not a proof of Rust/Lean refinement.
const REQUIRED_LEAN_FIXTURES: [&str; 5] = [
    "satisfying_assignment",
    "rejecting_assignment",
    "empty_formula",
    "empty_clause",
    "zero_variable_unit",
];

pub fn verify_lean_fixtures(input: &str) -> Result<usize, String> {
    let mut lines = input.lines();
    match lines.next().map(|line| line.trim_end_matches('\r')) {
        Some("IMIA-CNF-FIXTURES-V1") => {}
        _ => return Err("missing IMIA-CNF-FIXTURES-V1 header".into()),
    }

    let mut seen = std::collections::HashSet::new();
    let mut verified = 0usize;
    for (line_index, raw) in lines.enumerate() {
        let line_number = line_index + 2;
        let line = raw.trim_end_matches('\r');
        if line.is_empty() {
            return Err(format!(
                "fixture line {line_number}: blank rows are not allowed"
            ));
        }
        let fields: Vec<_> = line.split('\t').collect();
        if fields.len() != 4 {
            return Err(format!(
                "fixture line {line_number}: expected 4 tab-separated fields, found {}",
                fields.len()
            ));
        }
        let name = fields[0];
        if name.is_empty() || !seen.insert(name) {
            return Err(format!(
                "fixture line {line_number}: fixture name is empty or duplicated"
            ));
        }
        if !REQUIRED_LEAN_FIXTURES.contains(&name) {
            return Err(format!("fixture {name}: unexpected fixture name"));
        }
        let formula_bits = parse_fixture_bits(fields[1], "formula bits")
            .map_err(|error| format!("fixture {name}: {error}"))?;
        let assignment_bits = parse_fixture_bits(fields[2], "assignment bits")
            .map_err(|error| format!("fixture {name}: {error}"))?;
        let expected = match fields[3] {
            "0" => false,
            "1" => true,
            _ => {
                return Err(format!(
                    "fixture {name}: expected Lean result must be 0 or 1"
                ))
            }
        };

        let formula = decode_formula(&formula_bits)
            .map_err(|error| format!("fixture {name}: CNF decode failed: {error:?}"))?;
        if encode_formula(&formula) != formula_bits {
            return Err(format!("fixture {name}: formula encoding is not canonical"));
        }
        if !is_well_formed(&formula) {
            return Err(format!("fixture {name}: formula is not well-formed"));
        }
        if assignment_bits.len() != formula.variable_count {
            return Err(format!(
                "fixture {name}: assignment has {} values; expected {}",
                assignment_bits.len(),
                formula.variable_count
            ));
        }

        let actual = verify_assignment(&formula, &assignment_bits);
        if actual != expected {
            return Err(format!(
                "fixture {name}: Rust returned {actual}, Lean expected {expected}"
            ));
        }
        verified += 1;
    }

    let missing: Vec<_> = REQUIRED_LEAN_FIXTURES
        .iter()
        .copied()
        .filter(|name| !seen.contains(name))
        .collect();
    if !missing.is_empty() {
        return Err(format!(
            "fixture set incomplete; missing required fixtures: {}",
            missing.join(", ")
        ));
    }
    Ok(verified)
}

#[cfg(test)]
mod lean_fixture_tests {
    use super::*;

    fn bit_string(bits: &[bool]) -> String {
        bits.iter()
            .map(|bit| if *bit { '1' } else { '0' })
            .collect()
    }

    fn fixture_row(name: &str, formula: &Formula, assignment: &[bool], expected: bool) -> String {
        format!(
            "{}\t{}\t{}\t{}\n",
            name,
            bit_string(&encode_formula(formula)),
            bit_string(assignment),
            if expected { "1" } else { "0" }
        )
    }

    fn complete_fixture_set() -> String {
        let sample = Formula {
            variable_count: 2,
            clauses: vec![
                vec![
                    Literal {
                        variable_index: 0,
                        positive: true,
                    },
                    Literal {
                        variable_index: 1,
                        positive: false,
                    },
                ],
                vec![Literal {
                    variable_index: 1,
                    positive: true,
                }],
            ],
        };
        let empty_formula = Formula {
            variable_count: 0,
            clauses: vec![],
        };
        let empty_clause = Formula {
            variable_count: 0,
            clauses: vec![vec![]],
        };
        let zero_variable_unit = Formula {
            variable_count: 1,
            clauses: vec![vec![Literal {
                variable_index: 0,
                positive: false,
            }]],
        };

        let mut fixtures = String::from("IMIA-CNF-FIXTURES-V1\n");
        fixtures.push_str(&fixture_row(
            "satisfying_assignment",
            &sample,
            &[true, true],
            true,
        ));
        fixtures.push_str(&fixture_row(
            "rejecting_assignment",
            &sample,
            &[false, false],
            false,
        ));
        fixtures.push_str(&fixture_row("empty_formula", &empty_formula, &[], true));
        fixtures.push_str(&fixture_row("empty_clause", &empty_clause, &[], false));
        fixtures.push_str(&fixture_row(
            "zero_variable_unit",
            &zero_variable_unit,
            &[false],
            true,
        ));
        fixtures
    }

    #[test]
    fn accepts_exact_complete_lean_fixture_contract() {
        assert_eq!(verify_lean_fixtures(&complete_fixture_set()), Ok(5));
    }

    #[test]
    fn rejects_incomplete_fixture_sets_with_missing_names() {
        let fixtures = "IMIA-CNF-FIXTURES-V1\nempty_formula\t00\t\t1\n";
        let error = verify_lean_fixtures(fixtures).unwrap_err();
        assert!(error.contains("fixture set incomplete"));
        assert!(error.contains("satisfying_assignment"));
        assert!(error.contains("zero_variable_unit"));
    }

    #[test]
    fn rejects_unknown_fixture_names() {
        let fixtures = complete_fixture_set().replace("empty_formula\t", "unexpected_case\t");
        assert!(verify_lean_fixtures(&fixtures)
            .unwrap_err()
            .contains("unexpected fixture name"));
    }

    #[test]
    fn rejects_wrong_expected_result_and_malformed_rows() {
        let wrong = "IMIA-CNF-FIXTURES-V1\nempty_formula\t00\t\t0\n";
        assert!(verify_lean_fixtures(wrong)
            .unwrap_err()
            .contains("Rust returned true, Lean expected false"));

        let malformed = "IMIA-CNF-FIXTURES-V1\nempty_formula\t00\t\t1\textra\n";
        assert!(verify_lean_fixtures(malformed).is_err());
    }

    #[test]
    fn rejects_duplicate_names_and_noncanonical_trailing_bits() {
        let duplicate = concat!(
            "IMIA-CNF-FIXTURES-V1\n",
            "empty_formula\t00\t\t1\n",
            "empty_formula\t00\t\t1\n"
        );
        assert!(verify_lean_fixtures(duplicate)
            .unwrap_err()
            .contains("duplicated"));

        let trailing = "IMIA-CNF-FIXTURES-V1\nempty_formula\t001\t\t1\n";
        assert!(verify_lean_fixtures(trailing).is_err());
    }
}

pub mod certificate;
pub mod structural;
pub use structural::{build_cnf_graphs, CnfGraphs, SimpleGraph};
pub mod tree_decomposition;
pub use tree_decomposition::{verify_tree_decomposition, TreeDecomposition};

pub mod e25_isolated;
