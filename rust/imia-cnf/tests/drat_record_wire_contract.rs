use imia_cnf::drat::decode_drat_records;
use serde_json::json;

/// Locks the Rust parser's typed-record wire shape before a Lean-side decoder
/// consumes the same fixture bytes. This is a serialization contract test,
/// not yet a Rust-to-Lean refinement proof.
#[test]
fn typed_records_have_stable_lean_bridge_wire_shape() {
    let records = decode_drat_records(b"c header\n1 -2 0\nd 2 0\n", 2)
        .expect("valid bounded text-DRAT records");

    let wire = serde_json::to_value(&records).expect("records serialize");
    assert_eq!(
        wire,
        json!([
            {"kind": "Add", "clause": [1, -2], "line": 2},
            {"kind": "Delete", "clause": [2], "line": 3}
        ])
    );
}

#[test]
fn empty_clause_and_empty_deletion_keep_operation_identity() {
    let records =
        decode_drat_records(b"0\nd 0\n", 0).expect("empty clauses are syntactically valid records");
    let wire = serde_json::to_value(&records).expect("records serialize");
    assert_eq!(
        wire,
        json!([
            {"kind": "Add", "clause": [], "line": 1},
            {"kind": "Delete", "clause": [], "line": 2}
        ])
    );
}

#[test]
fn record_wire_output_preserves_literal_order_and_source_line() {
    let records = decode_drat_records(b"c first\n-3 1 0\n2 0\n", 3).expect("valid records");
    let wire = serde_json::to_value(&records).expect("records serialize");
    assert_eq!(
        wire,
        json!([
            {"kind": "Add", "clause": [-3, 1], "line": 2},
            {"kind": "Add", "clause": [2], "line": 3}
        ])
    );
}

#[test]
fn typed_record_decoder_keeps_literal_range_validation_strict() {
    assert!(decode_drat_records(b"3 0\n", 2)
        .unwrap_err()
        .0
        .contains("variable range"));
    assert!(decode_drat_records(b"-3 0\n", 2)
        .unwrap_err()
        .0
        .contains("variable range"));
}

/// The same fixture is validated by Python against the published JSON Schema.
/// This test makes the Rust serializer, shared bytes, and schema validator one
/// executable cross-language contract rather than three independent examples.
#[test]
fn rust_serialization_matches_shared_schema_fixture_byte_for_byte() {
    const FIXTURE: &str = include_str!("fixtures/drat_records.v1.json");
    let proof = b"c header\r\n1 -2 0\r\nd 2 0\r\n0\r\nd 0\r\n-3 1 0\r\n2 0\r\n";
    let records = decode_drat_records(proof, 3).expect("valid mixed-CRLF typed records");
    let serialized = serde_json::to_string_pretty(&records).expect("records serialize");

    assert_eq!(serialized, FIXTURE.trim_end());
    let fixture_value: serde_json::Value =
        serde_json::from_str(FIXTURE).expect("shared fixture is valid JSON");
    assert_eq!(
        serde_json::to_value(&records).expect("records serialize to JSON value"),
        fixture_value
    );
}


#[test]
fn variable_range_accepts_exact_header_boundary_and_rejects_zero_domain() {
    let positive = decode_drat_records(b"2 0\n", 2).expect("upper boundary is inclusive");
    assert_eq!(positive[0].clause, vec![2]);

    let negative = decode_drat_records(b"-2 0\n", 2).expect("negative upper boundary is inclusive");
    assert_eq!(negative[0].clause, vec![-2]);

    for proof in [b"1 0\n".as_slice(), b"-1 0\n".as_slice()] {
        assert!(
            decode_drat_records(proof, 0).is_err(),
            "a zero-variable DIMACS header admits no nonzero literal"
        );
    }
}

#[test]
fn out_of_range_literal_rejects_the_entire_record_sequence() {
    let error = decode_drat_records(b"1 0\n3 0\n", 2)
        .expect_err("later out-of-range record rejects the complete sequence");
    assert!(error.0.contains("variable range"));
}
