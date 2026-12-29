use imia_cnf::drat::decode_drat_records;
use serde_json::json;

/// Locks the Rust parser's typed-record wire shape before a Lean-side decoder
/// consumes the same fixture bytes. This is a serialization contract test,
/// not yet a Rust-to-Lean refinement proof.
#[test]
fn typed_records_have_stable_lean_bridge_wire_shape() {
    let records = decode_drat_records(b"c header\\n1 -2 0\\nd 2 0\\n", 2)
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
        decode_drat_records(b"0\\nd 0\\n", 0).expect("empty clauses are syntactically valid records");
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
    let records =
        decode_drat_records(b"c first\\n-3 1 0\\n2 0\\n", 3).expect("valid records");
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
    assert!(decode_drat_records(b"3 0\\n", 2)
        .unwrap_err()
        .0
        .contains("variable range"));
    assert!(decode_drat_records(b"-3 0\\n", 2)
        .unwrap_err()
        .0
        .contains("variable range"));
}
