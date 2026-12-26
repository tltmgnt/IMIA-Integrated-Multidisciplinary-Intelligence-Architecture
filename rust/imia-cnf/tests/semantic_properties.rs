//! W27.61 finite exhaustive properties for the Rust CNF representation.
//!
//! The bounded domain is explicit: at most two variables, at most two
//! clauses, and at most two literals per clause. These tests are executable
//! evidence, not a proof for arbitrary formulas.

use imia_cnf::{
    decode_formula, decode_formula_well_formed, encode_formula, eval_formula, is_well_formed,
    verify_assignment, Clause,
    Formula, Literal,
};

fn literal_universe(variable_count: usize) -> Vec<Literal> {
    (0..variable_count)
        .flat_map(|variable_index| {
            [true, false].into_iter().map(move |positive| Literal {
                variable_index,
                positive,
            })
        })
        .collect()
}

fn bounded_clauses(variable_count: usize) -> Vec<Clause> {
    let literals = literal_universe(variable_count);
    let mut clauses = vec![vec![]];
    for first in &literals {
        clauses.push(vec![first.clone()]);
        for second in &literals {
            clauses.push(vec![first.clone(), second.clone()]);
        }
    }
    clauses
}

fn bounded_formulas(variable_count: usize) -> Vec<Formula> {
    let clauses = bounded_clauses(variable_count);
    let mut formulas = vec![Formula {
        variable_count,
        clauses: vec![],
    }];
    for clause in &clauses {
        formulas.push(Formula {
            variable_count,
            clauses: vec![clause.clone()],
        });
        for second in &clauses {
            formulas.push(Formula {
                variable_count,
                clauses: vec![clause.clone(), second.clone()],
            });
        }
    }
    formulas
}

fn assignments(variable_count: usize) -> Vec<Vec<bool>> {
    (0..(1usize << variable_count))
        .map(|mask| {
            (0..variable_count)
                .map(|index| (mask & (1 << index)) != 0)
                .collect()
        })
        .collect()
}

#[test]
fn bounded_formula_encodings_round_trip_and_preserve_semantics() {
    let mut formula_count = 0usize;
    let mut assignment_count = 0usize;

    for variable_count in 0..=2 {
        for formula in bounded_formulas(variable_count) {
            formula_count += 1;
            let encoded = encode_formula(&formula);
            let decoded = decode_formula(&encoded).expect("encoder output must decode");
            assert_eq!(decoded, formula, "formula: {formula:?}");
            assert_eq!(encode_formula(&decoded), encoded);

            assert!(is_well_formed(&formula));
            for assignment in assignments(variable_count) {
                assignment_count += 1;
                let direct = eval_formula(&formula, &assignment);
                assert_eq!(
                    verify_assignment(&formula, &assignment),
                    direct,
                    "formula={formula:?}, assignment={assignment:?}"
                );
            }
        }
    }

    // Guard the test's declared domain against accidental narrowing.
    assert_eq!(formula_count, 3 + 57 + 463);
    assert!(assignment_count > formula_count);
}

#[test]
fn verifier_rejects_every_wrong_assignment_length_in_small_domain() {
    for variable_count in 0..=2 {
        for formula in bounded_formulas(variable_count) {
            for assignment in assignments(variable_count) {
                let mut short = assignment.clone();
                if !short.is_empty() {
                    short.pop();
                    assert!(!verify_assignment(&formula, &short));
                }
                let mut long = assignment.clone();
                long.push(false);
                assert!(!verify_assignment(&formula, &long));
            }
        }
    }
}

#[test]
fn decoder_rejects_truncation_and_exact_decoder_rejects_suffixes() {
    let formula = Formula {
        variable_count: 2,
        clauses: vec![vec![
            Literal {
                variable_index: 0,
                positive: true,
            },
            Literal {
                variable_index: 1,
                positive: false,
            },
        ]],
    };
    let encoded = encode_formula(&formula);
    for end in 0..encoded.len() {
        assert!(
            decode_formula(&encoded[..end]).is_err(),
            "truncated prefix unexpectedly decoded at length {end}"
        );
    }

    let mut suffixed = encoded;
    suffixed.push(true);
    assert!(decode_formula(&suffixed).is_err());
}
#[test]
fn validated_decoder_matches_lean_well_formed_acceptance_boundary() {
    // Lean decodeCNFFormula rejects this encoding because variable 0 is
    // outside a formula declaring zero variables. The syntax-only Rust API
    // intentionally remains permissive; the validated API matches the
    // Lean decoder's acceptance condition for this boundary case.
    let out_of_range = [false, true, false, true, false, false, true];
    let syntax_decoded = decode_formula(&out_of_range).expect("well-formed bit syntax");
    assert!(!is_well_formed(&syntax_decoded));
    assert!(decode_formula_well_formed(&out_of_range).is_err());

    let well_formed = Formula {
        variable_count: 1,
        clauses: vec![vec![Literal {
            variable_index: 0,
            positive: true,
        }]],
    };
    let encoded = encode_formula(&well_formed);
    assert_eq!(decode_formula_well_formed(&encoded), Ok(well_formed));

    // The validated API retains the exact decoder's structural rejections.
    assert!(decode_formula_well_formed(&encoded[..encoded.len() - 1]).is_err());
    let mut trailing = encoded;
    trailing.push(true);
    assert!(decode_formula_well_formed(&trailing).is_err());
}
