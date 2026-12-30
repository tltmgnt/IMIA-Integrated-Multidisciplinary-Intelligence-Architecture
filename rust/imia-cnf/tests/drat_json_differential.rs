use imia_cnf::drat::{DratRecord, DratRecordKind};
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct CorpusCase {
    id: String,
    variable_count: u64,
    expected: String,
    input: String,
}

fn rust_accepts(input: &str, variable_count: u64) -> bool {
    let records = match serde_json::from_str::<Vec<DratRecord>>(input) {
        Ok(records) => records,
        Err(_) => return false,
    };

    records.iter().all(|record| {
        let _operation_is_preserved = match &record.kind {
            DratRecordKind::Add | DratRecordKind::Delete => true,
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
fn shared_adversarial_corpus_exercises_production_rust_records() {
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
            "production Rust DratRecord disagrees with shared expected verdict for case {}",
            case.id
        );
    }
}

#[test]
fn production_record_deserializer_rejects_unknown_and_duplicate_fields() {
    let extra = r#"[{"kind":"Add","clause":[1],"line":1,"extra":true}]"#;
    let duplicate = r#"[{"kind":"Add","kind":"Delete","clause":[1],"line":1}]"#;
    assert!(serde_json::from_str::<Vec<DratRecord>>(extra).is_err());
    assert!(serde_json::from_str::<Vec<DratRecord>>(duplicate).is_err());
}
