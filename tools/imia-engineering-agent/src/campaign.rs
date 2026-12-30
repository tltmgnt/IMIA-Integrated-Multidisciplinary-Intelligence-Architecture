//! JSON campaign manifest adapter for the typed independent-review contracts.
use imia_independent_review::campaign::{
    Campaign, EvidenceRecord, Gate, GateState, PullRequestState, Workstream, WorkstreamKind,
    CAMPAIGN_SCHEMA,
};
use serde::de::{MapAccess, SeqAccess, Visitor};
use serde::{Deserialize, Deserializer};
use serde_json::{Map, Number, Value};
use std::collections::BTreeSet;
use std::fmt;
use std::fs;
use std::path::{Component, Path};

/// A JSON value visitor that rejects duplicate object keys before serde_json::Value
/// can silently collapse them. JSON string keys are decoded by serde_json first,
/// so escaped spellings such as "status" and "\\u0073tatus" collide here.
#[derive(Debug)]
enum UniqueJson {
    Null,
    Bool(bool),
    Number(Number),
    String(String),
    Array(Vec<UniqueJson>),
    Object(Map<String, Value>),
}

impl<'de> Deserialize<'de> for UniqueJson {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        struct UniqueVisitor;

        impl<'de> Visitor<'de> for UniqueVisitor {
            type Value = UniqueJson;

            fn expecting(&self, formatter: &mut fmt::Formatter) -> fmt::Result {
                formatter.write_str("a JSON value with unique object keys")
            }

            fn visit_unit<E>(self) -> Result<Self::Value, E> {
                Ok(UniqueJson::Null)
            }
            fn visit_none<E>(self) -> Result<Self::Value, E> {
                Ok(UniqueJson::Null)
            }
            fn visit_bool<E>(self, value: bool) -> Result<Self::Value, E> {
                Ok(UniqueJson::Bool(value))
            }
            fn visit_i64<E>(self, value: i64) -> Result<Self::Value, E> {
                Ok(UniqueJson::Number(value.into()))
            }
            fn visit_u64<E>(self, value: u64) -> Result<Self::Value, E> {
                Ok(UniqueJson::Number(value.into()))
            }
            fn visit_f64<E: serde::de::Error>(self, value: f64) -> Result<Self::Value, E> {
                Number::from_f64(value)
                    .map(UniqueJson::Number)
                    .ok_or_else(|| E::custom("non-finite JSON number"))
            }
            fn visit_str<E>(self, value: &str) -> Result<Self::Value, E> {
                Ok(UniqueJson::String(value.to_owned()))
            }
            fn visit_string<E>(self, value: String) -> Result<Self::Value, E> {
                Ok(UniqueJson::String(value))
            }

            fn visit_seq<A>(self, mut seq: A) -> Result<Self::Value, A::Error>
            where
                A: SeqAccess<'de>,
            {
                let mut values = Vec::new();
                while let Some(value) = seq.next_element()? {
                    values.push(value);
                }
                Ok(UniqueJson::Array(values))
            }

            fn visit_map<A>(self, mut map: A) -> Result<Self::Value, A::Error>
            where
                A: MapAccess<'de>,
            {
                // The shared independent-review crate enables serde_json's
                // arbitrary_precision feature. In that mode serde_json presents
                // number tokens to custom visitors as a singleton map using this
                // private key. Decode that representation back into Number rather
                // than misclassifying fractions/exponents as ordinary JSON objects.
                const ARBITRARY_PRECISION_NUMBER: &str = "$serde_json::private::Number";

                let mut entries = Vec::new();
                let mut seen = BTreeSet::new();
                while let Some((key, value)) = map.next_entry::<String, UniqueJson>()? {
                    if !seen.insert(key.clone()) {
                        return Err(serde::de::Error::custom(format!(
                            "duplicate JSON object key: {key}"
                        )));
                    }
                    entries.push((key, value));
                }

                if entries.len() == 1 && entries[0].0 == ARBITRARY_PRECISION_NUMBER {
                    if let UniqueJson::String(raw_number) = entries.pop().expect("one entry").1 {
                        return raw_number
                            .parse::<Number>()
                            .map(UniqueJson::Number)
                            .map_err(serde::de::Error::custom);
                    }
                    return Err(serde::de::Error::custom(
                        "invalid arbitrary-precision JSON number representation",
                    ));
                }

                let mut values = Map::new();
                for (key, value) in entries {
                    values.insert(key, value.into_value());
                }
                Ok(UniqueJson::Object(values))
            }
        }

        deserializer.deserialize_any(UniqueVisitor)
    }
}

impl UniqueJson {
    fn into_value(self) -> Value {
        match self {
            Self::Null => Value::Null,
            Self::Bool(value) => Value::Bool(value),
            Self::Number(value) => Value::Number(value),
            Self::String(value) => Value::String(value),
            Self::Array(values) => Value::Array(values.into_iter().map(Self::into_value).collect()),
            Self::Object(values) => Value::Object(values),
        }
    }
}

fn parse_unique_json(bytes: &[u8]) -> Result<Value, String> {
    let parsed: UniqueJson =
        serde_json::from_slice(bytes).map_err(|error| format!("invalid campaign JSON: {error}"))?;
    Ok(parsed.into_value())
}

fn field<'a>(value: &'a Value, name: &str) -> Result<&'a Value, String> {
    value
        .get(name)
        .ok_or_else(|| format!("missing field: {name}"))
}

fn string(value: &Value, name: &str) -> Result<String, String> {
    field(value, name)?
        .as_str()
        .map(str::to_owned)
        .ok_or_else(|| format!("{name} must be a string"))
}

fn map_pr_state(value: &str) -> Result<PullRequestState, String> {
    match value {
        "OPEN" => Ok(PullRequestState::Open),
        "DRAFT" => Ok(PullRequestState::Draft),
        "MERGED" => Ok(PullRequestState::Merged),
        "CLOSED_UNMERGED" => Ok(PullRequestState::ClosedUnmerged),
        _ => Err(format!("unsupported PR state: {value}")),
    }
}

fn map_gate_state(value: &str) -> Result<GateState, String> {
    match value {
        "PASS" => Ok(GateState::Pass),
        "FAIL" => Ok(GateState::Fail),
        "PENDING" => Ok(GateState::Pending),
        "NOT_ESTABLISHED" => Ok(GateState::NotEstablished),
        "NOT_APPLICABLE" => Ok(GateState::NotApplicable),
        _ => Err(format!("unsupported gate state: {value}")),
    }
}

/// Validate a campaign manifest using the shared independent-review contract.
/// The manifest path must be repository-relative and may not traverse parents.
pub fn audit(root: &Path, relative: &str) -> Result<String, String> {
    let rel = Path::new(relative);
    if rel.is_absolute()
        || rel.components().any(|part| {
            matches!(
                part,
                Component::ParentDir | Component::RootDir | Component::Prefix(_)
            )
        })
    {
        return Err("campaign path must be repository-relative without parent traversal".into());
    }
    let canonical_root = root
        .canonicalize()
        .map_err(|error| format!("cannot resolve repository root: {error}"))?;
    let path = canonical_root.join(rel);
    let canonical_path = path
        .canonicalize()
        .map_err(|error| format!("cannot resolve campaign manifest path: {error}"))?;
    if !canonical_path.starts_with(&canonical_root) {
        return Err("campaign manifest path escapes repository root (including symlinks)".into());
    }
    let bytes = fs::read(&canonical_path)
        .map_err(|error| format!("cannot read campaign manifest: {error}"))?;
    let json = parse_unique_json(&bytes)?;
    let schema_version = string(&json, "schema_version")?;
    if schema_version != "imia.dual_pr_campaign.v1" {
        return Err(format!(
            "unsupported campaign schema version: {schema_version}"
        ));
    }
    let policy = field(&json, "policy")?;
    for (key, expected) in [
        ("cross_workstream_evidence", "forbidden"),
        ("historical_pr_mutation", "forbidden"),
        ("merge_authority", "human_only"),
        ("unknown_result", "never_pass"),
    ] {
        if string(policy, key)? != expected {
            return Err(format!("unsafe campaign policy: {key} must be {expected}"));
        }
    }
    let global_rows = field(&json, "global_gates")?
        .as_array()
        .ok_or("global_gates must be an array")?;
    if global_rows.is_empty() {
        return Err("campaign must define at least one global gate".into());
    }
    let global_gate_count = global_rows.len();
    let global_blockers = global_rows
        .iter()
        .filter(|gate| gate.get("status").and_then(Value::as_str) != Some("PASS"))
        .count();

    let id = string(&json, "campaign_id")?;
    let rows = field(&json, "workstreams")?
        .as_array()
        .ok_or("workstreams must be an array")?;
    if rows.is_empty() {
        return Err("campaign must contain at least one workstream".into());
    }

    let mut workstreams = Vec::new();
    let mut evidence = Vec::new();
    let mut gates = Vec::new();
    for row in rows {
        let stream_id = string(row, "workstream_id")?;
        let role = string(row, "role")?;
        let kind = match role.as_str() {
            "active_repair" => WorkstreamKind::ActivePullRequest,
            "historical_baseline" => WorkstreamKind::HistoricalBaseline,
            _ => return Err(format!("unsupported workstream role: {role}")),
        };
        let status = string(row, "status")?;
        let pr_state = map_pr_state(&status)?;
        let pull_request = field(row, "pull_request")?
            .as_u64()
            .ok_or("pull_request must be a positive integer")?;
        let head_sha = string(row, "head_sha")?;
        let merge_commit_sha = match row.get("merge_commit_sha") {
            None | Some(Value::Null) => None,
            Some(value) => Some(
                value
                    .as_str()
                    .ok_or("merge_commit_sha must be a string")?
                    .to_owned(),
            ),
        };
        workstreams.push(Workstream {
            id: stream_id.clone(),
            pull_request,
            kind,
            pr_state,
            head_sha: head_sha.clone(),
            merge_commit_sha,
        });

        let gate_rows = field(row, "gates")?
            .as_array()
            .ok_or("workstream gates must be an array")?;
        for gate_row in gate_rows {
            let gate_id = string(gate_row, "gate_id")?;
            let evidence_type = string(gate_row, "evidence_type")?;
            let state = map_gate_state(&string(gate_row, "status")?)?;
            let required = match gate_row.get("required") {
                None => true,
                Some(value) => value.as_bool().ok_or("gate required must be a boolean")?,
            };
            evidence.push(EvidenceRecord {
                id: gate_id.clone(),
                workstream_id: stream_id.clone(),
                source_sha: head_sha.clone(),
                evidence_type,
                gate_state: state,
                artifact_sha256: None,
            });
            gates.push(Gate {
                id: gate_id.clone(),
                workstream_id: stream_id.clone(),
                required,
                evidence_ids: vec![gate_id],
            });
        }
    }

    let campaign = Campaign {
        schema: CAMPAIGN_SCHEMA.into(),
        id,
        workstreams,
        evidence,
        gates,
        decisions: Vec::new(),
    };
    match campaign.validate() {
        Ok(()) if global_blockers == 0 => Ok(format!(
            "CAMPAIGN_VALID\nworkstreams={}\nevidence_records={}\nrequired_gates={}\nglobal_gates={}\nacceptance=NOT_DECIDED\n",
            campaign.workstreams.len(), campaign.evidence.len(), campaign.gates.len(), global_gate_count
        )),
        Ok(()) => Ok(format!(
            "CAMPAIGN_BLOCKED\nreason=global_gates_not_passed\nglobal_blockers={}\nworkstreams={}\nevidence_records={}\nrequired_gates={}\nacceptance=NOT_DECIDED\n",
            global_blockers, campaign.workstreams.len(), campaign.evidence.len(), campaign.gates.len()
        )),
        Err(error) => {
            let blocked = matches!(
                error,
                imia_independent_review::campaign::CampaignError::RequiredGateNotPassed
                    | imia_independent_review::campaign::CampaignError::MissingRequiredEvidence
            );
            if blocked {
                Ok(format!(
                    "CAMPAIGN_BLOCKED\nreason={error:?}\nglobal_blockers={}\nworkstreams={}\nevidence_records={}\nrequired_gates={}\nacceptance=NOT_DECIDED\n",
                    global_blockers, campaign.workstreams.len(), campaign.evidence.len(), campaign.gates.len()
                ))
            } else {
                Err(format!("campaign contract invalid: {error:?}"))
            }
        }
    }
}

#[cfg(all(test, unix))]
mod path_security_tests {
    use super::audit;
    use std::fs;
    use std::os::unix::fs::symlink;
    use std::path::PathBuf;
    use std::time::{SystemTime, UNIX_EPOCH};

    struct TestTree(PathBuf);

    impl TestTree {
        fn new() -> Self {
            let nonce = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .expect("system clock must be after epoch")
                .as_nanos();
            let root = std::env::temp_dir().join(format!(
                "imia-campaign-path-test-{}-{nonce}",
                std::process::id()
            ));
            fs::create_dir_all(&root).expect("create test tree");
            Self(root)
        }

        fn path(&self) -> &std::path::Path {
            &self.0
        }
    }

    impl Drop for TestTree {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn rejects_manifest_file_symlink_that_escapes_repository() {
        let tree = TestTree::new();
        let repository = tree.path().join("repository");
        let outside = tree.path().join("outside");
        fs::create_dir_all(&repository).expect("create repository");
        fs::create_dir_all(&outside).expect("create outside directory");
        let outside_manifest = outside.join("campaign.json");
        fs::write(&outside_manifest, b"{}").expect("write outside manifest");
        symlink(&outside_manifest, repository.join("campaign.json"))
            .expect("create manifest symlink");

        let error = audit(&repository, "campaign.json")
            .expect_err("manifest symlink outside repository must fail closed");
        assert!(error.contains("escapes repository root"));
    }

    #[test]
    fn rejects_parent_directory_symlink_that_escapes_repository() {
        let tree = TestTree::new();
        let repository = tree.path().join("repository");
        let outside = tree.path().join("outside");
        fs::create_dir_all(&repository).expect("create repository");
        fs::create_dir_all(&outside).expect("create outside directory");
        fs::write(outside.join("campaign.json"), b"{}").expect("write outside manifest");
        symlink(&outside, repository.join("linked")).expect("create directory symlink");

        let error = audit(&repository, "linked/campaign.json")
            .expect_err("parent directory symlink outside repository must fail closed");
        assert!(error.contains("escapes repository root"));
    }
}

#[cfg(test)]
mod parser_tests {
    use super::parse_unique_json;

    #[test]
    fn accepts_escaped_json_field_names_and_decodes_them() {
        let value = parse_unique_json(br#"{"sta\u0074us":"PASS","nested":{"gate_id":"g1"}}"#)
            .expect("escaped JSON field names are valid");
        assert_eq!(value["status"], "PASS");
    }

    #[test]
    fn rejects_duplicate_literal_object_keys() {
        let error = parse_unique_json(br#"{"status":"PASS","status":"FAIL"}"#)
            .expect_err("duplicate keys must fail closed");
        assert!(error.contains("duplicate JSON object key: status"));
    }

    #[test]
    fn rejects_duplicate_keys_after_json_escape_decoding() {
        let error = parse_unique_json(br#"{"status":"PASS","sta\u0074us":"FAIL"}"#)
            .expect_err("escaped duplicate keys must fail closed");
        assert!(error.contains("duplicate JSON object key: status"));
    }

    #[test]
    fn duplicate_detection_is_recursive() {
        let error = parse_unique_json(br#"{"outer":{"gate":"a","gate":"b"}}"#)
            .expect_err("nested duplicate keys must fail closed");
        assert!(error.contains("duplicate JSON object key: gate"));
    }

    #[test]
    fn rejects_malformed_and_trailing_json() {
        for bytes in [
            br#"{"status":"PASS""#.as_slice(),
            br#"{"status":"\x"}"#.as_slice(),
            br#"{"status":"PASS"} trailing"#.as_slice(),
        ] {
            assert!(
                parse_unique_json(bytes).is_err(),
                "malformed or trailing JSON must fail closed"
            );
        }
    }

    #[test]
    fn preserves_integer_fraction_and_exponent_number_forms() {
        let value = parse_unique_json(
            br#"{"max_u64":18446744073709551615,"fraction":1.25,"exponent":1e3}"#,
        )
        .expect("valid JSON numeric forms should parse");
        assert_eq!(value["max_u64"].as_u64(), Some(u64::MAX));
        assert_eq!(value["fraction"].as_f64(), Some(1.25));
        assert_eq!(value["exponent"].as_f64(), Some(1000.0));
    }
}
