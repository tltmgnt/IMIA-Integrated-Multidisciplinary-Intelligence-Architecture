//! JSON campaign manifest adapter for the typed independent-review contracts.
use imia_independent_review::campaign::{
    Campaign, EvidenceRecord, Gate, GateState, PullRequestState, Workstream, WorkstreamKind,
    CAMPAIGN_SCHEMA,
};
use serde_json::Value;
use std::fs;
use std::path::{Component, Path};

fn field<'a>(value: &'a Value, name: &str) -> Result<&'a Value, String> {
    value.get(name).ok_or_else(|| format!("missing field: {name}"))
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
        || rel.components().any(|part| matches!(part, Component::ParentDir | Component::RootDir | Component::Prefix(_)))
    {
        return Err("campaign path must be repository-relative without parent traversal".into());
    }
    let path = root.join(rel);
    let bytes = fs::read(&path).map_err(|e| format!("cannot read campaign manifest: {e}"))?;
    let json: Value = serde_json::from_slice(&bytes)
        .map_err(|e| format!("invalid campaign JSON: {e}"))?;
    let schema_version = string(&json, "schema_version")?;
    if schema_version != "imia.dual_pr_campaign.v1" {
        return Err(format!("unsupported campaign schema version: {schema_version}"));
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
    let global_rows = field(&json, "global_gates")?.as_array()
        .ok_or("global_gates must be an array")?;
    if global_rows.is_empty() {
        return Err("campaign must define at least one global gate".into());
    }
    let global_gate_count = global_rows.len();
    let global_blockers = global_rows.iter().filter(|gate| {
        gate.get("status").and_then(Value::as_str) != Some("PASS")
    }).count();

    let id = string(&json, "campaign_id")?;
    let rows = field(&json, "workstreams")?.as_array()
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
        let pull_request = field(row, "pull_request")?.as_u64()
            .ok_or("pull_request must be a positive integer")?;
        let head_sha = string(row, "head_sha")?;
        let merge_commit_sha = match row.get("merge_commit_sha") {
            None | Some(Value::Null) => None,
            Some(value) => Some(
                value.as_str()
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

        let gate_rows = field(row, "gates")?.as_array()
            .ok_or("workstream gates must be an array")?;
        for gate_row in gate_rows {
            let gate_id = string(gate_row, "gate_id")?;
            let evidence_type = string(gate_row, "evidence_type")?;
            let state = map_gate_state(&string(gate_row, "status")?)?;
            let required = match gate_row.get("required") {
                None => true,
                Some(value) => value
                    .as_bool()
                    .ok_or("gate required must be a boolean")?,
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
