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
        assert!(verify_assignment(&formula, &[false, true]));
        assert!(!verify_assignment(&formula, &[true]));
        assert!(!verify_assignment(&formula, &[false, false]));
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
