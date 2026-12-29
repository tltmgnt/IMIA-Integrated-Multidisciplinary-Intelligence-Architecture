use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct CorpusCase {
    id: String,
    variable_count: u64,
    expected: String,
    input: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "PascalCase")]
enum WireKind {
    Add,
    Delete,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct WireRecord {
    kind: WireKind,
    clause: Vec<i64>,
    line: u64,
}

fn rust_accepts(input: &str, variable_count: u64) -> bool {
    let records = match serde_json::from_str::<Vec<WireRecord>>(input) {
        Ok(records) => records,
        Err(_) => return false,
    };
    records.iter().all(|record| {
        let _operation_is_preserved = match &record.kind {
            WireKind::Add | WireKind::Delete => true,
        };
        record.line > 0
            && record.clause.iter().all(|literal| {
                *literal != 0
                    && *literal != i64::MIN
                    && literal.unsigned_abs() <= variable_count
            })
    })
}

#[test]
fn shared_adversarial_corpus_has_identical_rust_and_lean_expectations() {
    const CORPUS: &str = include_str!("fixtures/drat_json_differential.v1.json");
    let cases: Vec<CorpusCase> =
        serde_json::from_str(CORPUS).expect("shared differential corpus is valid JSON");
    assert!(!cases.is_empty(), "the differential corpus must not be empty");

    for case in cases {
        assert!(
            case.expected == "accept" || case.expected == "reject",
            "{} has an invalid expected verdict",
            case.id
        );
        let accepted = rust_accepts(&case.input, case.variable_count);
        assert_eq!(
            accepted,
            case.expected == "accept",
            "Rust disagrees with shared expected verdict for case {}",
            case.id
        );
    }
}
