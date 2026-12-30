//! Evidence-gated task orchestration primitives.
//! Reads the canonical registry; does not create a competing event catalog.

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};
use std::fs::{self, File, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

pub const REGISTRY_PATH: &str = "research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json";
pub const TASK_ROOT: &str = ".imia/engineering-agent/tasks";
const DIMENSIONS: [&str; 6] = [
    "detection",
    "classification",
    "handling",
    "evidence_persistence",
    "recovery",
    "governance",
];
const STATES: [&str; 6] = [
    "NOT_IMPLEMENTED",
    "PARTIAL",
    "BLOCKED",
    "PASS",
    "NOT_APPLICABLE",
    "UNKNOWN",
];

#[derive(Serialize, Deserialize)]
struct Task {
    schema: String,
    task_id: String,
    title: String,
    created_at: u64,
    initial_commit: String,
}

#[derive(Clone, Serialize, Deserialize)]
struct Body {
    sequence: u64,
    previous_digest: String,
    event_type: String,
    occurred_at: u64,
    payload: Value,
}

#[derive(Serialize, Deserialize)]
struct Envelope {
    body: Body,
    digest: String,
}

#[derive(Clone, Serialize, Deserialize)]
struct Evidence {
    evidence_id: String,
    kind: String,
    commit_sha: String,
    reference: String,
    result: String,
    recorded_at: u64,
}

struct Lock(PathBuf);
impl Drop for Lock {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.0);
    }
}

fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs()
}
fn hash(bytes: &[u8]) -> String {
    let mut h = Sha256::new();
    h.update(bytes);
    format!("{:x}", h.finalize())
}
fn valid_sha(s: &str) -> bool {
    s.len() == 40
        && s.bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}
fn valid_id(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 100
        && s != "."
        && s != ".."
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.'))
}
fn task_dir(root: &Path, id: &str) -> Result<PathBuf, String> {
    if !valid_id(id) {
        return Err("invalid task identifier".into());
    }
    Ok(root.join(TASK_ROOT).join(id))
}
fn log_path(root: &Path, id: &str) -> Result<PathBuf, String> {
    Ok(task_dir(root, id)?.join("events.jsonl"))
}
fn lock(path: &Path) -> Result<Lock, String> {
    let p = path.with_extension("lock");
    OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&p)
        .map_err(|e| {
            if e.kind() == std::io::ErrorKind::AlreadyExists {
                "task event log is locked".into()
            } else {
                format!("cannot lock event log: {e}")
            }
        })?;
    Ok(Lock(p))
}
fn read_log(path: &Path) -> Result<Vec<Envelope>, String> {
    if !path.exists() {
        return Ok(vec![]);
    }
    let file = File::open(path).map_err(|e| format!("cannot read event log: {e}"))?;
    let mut rows = vec![];
    let mut previous = "0".repeat(64);
    for (i, line) in BufReader::new(file).lines().enumerate() {
        let line = line.map_err(|e| format!("event log read error: {e}"))?;
        if line.trim().is_empty() {
            return Err(format!("empty event log line {}", i + 1));
        }
        let row: Envelope = serde_json::from_str(&line)
            .map_err(|e| format!("invalid event line {}: {e}", i + 1))?;
        if row.body.sequence != i as u64 || row.body.previous_digest != previous {
            return Err(format!(
                "event chain sequence/predecessor mismatch at line {}",
                i + 1
            ));
        }
        let bytes = serde_json::to_vec(&row.body).map_err(|e| e.to_string())?;
        let actual = hash(&bytes);
        if row.digest != actual {
            return Err(format!("event digest mismatch at line {}", i + 1));
        }
        previous = actual;
        rows.push(row);
    }
    Ok(rows)
}
fn append(root: &Path, id: &str, kind: &str, payload: Value) -> Result<String, String> {
    let path = log_path(root, id)?;
    fs::create_dir_all(path.parent().ok_or("invalid task path")?).map_err(|e| e.to_string())?;
    let _guard = lock(&path)?;
    let rows = read_log(&path)?;
    // Recheck uniqueness and governance preconditions while holding the append lock.
    if kind == "eventuality_observed" {
        let occurrence_id = payload
            .get("occurrence_id")
            .and_then(Value::as_str)
            .ok_or("eventuality event has no occurrence_id")?;
        if rows.iter().any(|row| {
            row.body.event_type == "eventuality_observed"
                && row
                    .body
                    .payload
                    .get("occurrence_id")
                    .and_then(Value::as_str)
                    == Some(occurrence_id)
        }) {
            return Err(format!("duplicate eventuality occurrence: {occurrence_id}"));
        }
    }
    if kind == "evidence_recorded" {
        let evidence_id = payload
            .get("evidence_id")
            .and_then(Value::as_str)
            .ok_or("evidence event has no evidence_id")?;
        if evidence(&rows)
            .iter()
            .any(|item| item.evidence_id == evidence_id)
        {
            return Err(format!("duplicate evidence ID: {evidence_id}"));
        }
    }
    if kind == "governance_transition" {
        let from = payload
            .get("from")
            .and_then(Value::as_str)
            .ok_or("transition has no from state")?;
        let to = payload
            .get("to")
            .and_then(Value::as_str)
            .ok_or("transition has no target state")?;
        if state(&rows) != from || !allowed(from, to) {
            return Err("governance state changed concurrently; reload task status".into());
        }
        let bound_commit = payload
            .get("commit_sha")
            .and_then(Value::as_str)
            .ok_or("transition has no commit binding")?;
        if git_head(root)? != bound_commit {
            return Err("Git HEAD changed before governance append; evidence is stale".into());
        }
        let records = evidence(&rows);
        let gate_passes = match to {
            "SUPPORTED" => records
                .iter()
                .any(|e| e.result == "PASS" && e.commit_sha == bound_commit),
            "REPRODUCED" => has_evidence(&records, "independent_reproduction", bound_commit),
            "VALIDATED" => {
                has_evidence(&records, "verification", bound_commit)
                    && has_evidence(&records, "independent_reproduction", bound_commit)
            }
            "STABLE" => {
                has_evidence(&records, "adversarial", bound_commit)
                    && has_evidence(&records, "recovery", bound_commit)
            }
            "ASSURED" => has_evidence(&records, "human_approval", bound_commit),
            _ => true,
        };
        if !gate_passes {
            return Err(format!("evidence gate for {to} changed before append"));
        }
    }
    let body = Body {
        sequence: rows.len() as u64,
        previous_digest: rows
            .last()
            .map(|r| r.digest.clone())
            .unwrap_or_else(|| "0".repeat(64)),
        event_type: kind.into(),
        occurred_at: now(),
        payload,
    };
    let digest = hash(&serde_json::to_vec(&body).map_err(|e| e.to_string())?);
    let envelope = Envelope {
        body,
        digest: digest.clone(),
    };
    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(&path)
        .map_err(|e| e.to_string())?;
    serde_json::to_writer(&mut file, &envelope).map_err(|e| e.to_string())?;
    file.write_all(b"\n").map_err(|e| e.to_string())?;
    file.sync_all().map_err(|e| e.to_string())?;
    Ok(digest)
}
fn state(rows: &[Envelope]) -> String {
    rows.iter()
        .rev()
        .find(|r| r.body.event_type == "governance_transition")
        .and_then(|r| r.body.payload.get("to"))
        .and_then(Value::as_str)
        .unwrap_or("PROPOSED")
        .to_string()
}
fn evidence(rows: &[Envelope]) -> Vec<Evidence> {
    rows.iter()
        .filter(|r| r.body.event_type == "evidence_recorded")
        .filter_map(|r| serde_json::from_value(r.body.payload.clone()).ok())
        .collect()
}
fn git_head(root: &Path) -> Result<String, String> {
    let out = Command::new("git")
        .args(["rev-parse", "HEAD"])
        .current_dir(root)
        .output()
        .map_err(|e| format!("cannot inspect git HEAD: {e}"))?;
    if !out.status.success() {
        return Err("not a readable Git checkout".into());
    }
    let sha = String::from_utf8_lossy(&out.stdout).trim().to_string();
    if !valid_sha(&sha) {
        return Err("invalid Git HEAD SHA".into());
    }
    Ok(sha)
}
fn has_evidence(rows: &[Evidence], kind: &str, commit: &str) -> bool {
    rows.iter()
        .any(|e| e.kind == kind && e.result == "PASS" && e.commit_sha == commit)
}
fn allowed(from: &str, to: &str) -> bool {
    matches!(
        (from, to),
        ("PROPOSED", "UNDER_REVIEW")
            | (
                "UNDER_REVIEW",
                "SUPPORTED" | "REJECTED" | "INCONCLUSIVE" | "BLOCKED"
            )
            | ("SUPPORTED", "REPRODUCED" | "INCONCLUSIVE" | "REVOKED")
            | ("REPRODUCED", "VALIDATED" | "INCONCLUSIVE" | "REVOKED")
            | ("VALIDATED", "STABLE" | "REVOKED")
            | ("STABLE", "ASSURED" | "REVOKED")
            | ("ASSURED", "REVOKED")
            | ("BLOCKED" | "INCONCLUSIVE", "UNDER_REVIEW")
    )
}

pub fn catalog_audit(root: &Path) -> Result<String, String> {
    let path = root.join(REGISTRY_PATH);
    let bytes = fs::read(&path).map_err(|e| format!("cannot read canonical registry: {e}"))?;
    let v: Value =
        serde_json::from_slice(&bytes).map_err(|e| format!("invalid registry JSON: {e}"))?;
    if v.get("registry_id").and_then(Value::as_str)
        != Some("imia.omega.universal_eventuality_registry")
    {
        return Err("unexpected registry identity".into());
    }
    let events = v
        .get("events")
        .and_then(Value::as_array)
        .ok_or("registry events array missing")?;
    if events.len() != 160 || v.get("catalog_event_count").and_then(Value::as_u64) != Some(160) {
        return Err(format!("expected 160 events; found {}", events.len()));
    }
    let mut ids = BTreeSet::new();
    let mut mappings = BTreeMap::<String, usize>::new();
    let mut counts = BTreeMap::<String, BTreeMap<String, usize>>::new();
    for d in DIMENSIONS {
        counts.insert(
            d.into(),
            STATES.iter().map(|s| (s.to_string(), 0)).collect(),
        );
    }
    for (i, event) in events.iter().enumerate() {
        let expected = format!("E{:03}", i + 1);
        let id = event
            .get("event_id")
            .and_then(Value::as_str)
            .ok_or("event_id missing")?;
        if id != expected || !ids.insert(id.to_string()) {
            return Err(format!("expected unique ordered {expected}; found {id}"));
        }
        let mapping = event
            .get("mapping_status")
            .and_then(Value::as_str)
            .unwrap_or("UNKNOWN");
        if !["UNMAPPED", "PARTIALLY_MAPPED", "MAPPED", "VERIFIED"].contains(&mapping) {
            return Err(format!("{id} has invalid mapping status {mapping}"));
        }
        *mappings.entry(mapping.into()).or_default() += 1;
        let coverage = event
            .get("coverage")
            .and_then(Value::as_object)
            .ok_or("coverage object missing")?;
        for d in DIMENSIONS {
            let status = coverage
                .get(d)
                .and_then(Value::as_str)
                .ok_or_else(|| format!("{id} missing {d}"))?;
            if !STATES.contains(&status) {
                return Err(format!("{id} has invalid {d} status {status}"));
            }
            *counts.get_mut(d).unwrap().get_mut(status).unwrap() += 1;
        }
    }
    let mut out = format!("# Canonical Eventuality Registry Audit\n\n- Events: 160\n- Registry SHA-256: {}\n- Scope: {}\n\n", hash(&bytes), v.get("inventory_scope").and_then(Value::as_str).unwrap_or("unspecified"));
    out.push_str("## Mapping status\n\n| Status | Count |\n|---|---:|\n");
    for (k, n) in mappings {
        out.push_str(&format!("| {k} | {n} |\n"));
    }
    out.push_str("\n## Coverage\n\n| Dimension | Not implemented | Partial | Blocked | Pass | N/A | Unknown |\n|---|---:|---:|---:|---:|---:|---:|\n");
    for (d, c) in counts {
        out.push_str(&format!(
            "| {d} | {} | {} | {} | {} | {} | {} |\n",
            c["NOT_IMPLEMENTED"],
            c["PARTIAL"],
            c["BLOCKED"],
            c["PASS"],
            c["NOT_APPLICABLE"],
            c["UNKNOWN"]
        ));
    }
    out.push_str("\nCatalog integrity only; this does not prove implementation coverage or exhaustiveness.\n");
    Ok(out)
}

pub const E14_OVERLAY_PATH: &str = "docs/E14_MASTER_EVENTUALITY_REGISTRY.json";
pub const E14_GRAPH_PATH: &str = "docs/E14_EVENT_DEPENDENCY_GRAPH.json";

/// Audits the E14-local taxonomy overlay against its non-authoritative boundary.
/// Canonical event identity and runtime coverage remain owned by the universal
/// registry and assurance crate; this command never assigns EV-to-E mappings.
pub fn e14_taxonomy_audit(root: &Path) -> Result<String, String> {
    // The canonical registry remains the source of event identity and coverage.
    let _canonical_audit = catalog_audit(root)?;
    let overlay_bytes = fs::read(root.join(E14_OVERLAY_PATH))
        .map_err(|e| format!("cannot read E14 taxonomy overlay: {e}"))?;
    let overlay: Value = serde_json::from_slice(&overlay_bytes)
        .map_err(|e| format!("invalid E14 taxonomy JSON: {e}"))?;
    if overlay.get("registry_role").and_then(Value::as_str)
        != Some("E14_CLASSIFICATION_OVERLAY_NOT_AUTHORITATIVE")
    {
        return Err("E14 taxonomy must remain a non-authoritative overlay".into());
    }
    if overlay.get("authoritative_source").and_then(Value::as_str) != Some(REGISTRY_PATH) {
        return Err("E14 taxonomy must reference the canonical universal registry".into());
    }
    let events = overlay
        .get("scenarios")
        .and_then(Value::as_array)
        .ok_or("E14 taxonomy scenarios array missing")?;
    if events.len() != 160 {
        return Err(format!(
            "expected 160 E14 taxonomy entries; found {}",
            events.len()
        ));
    }
    for (index, event) in events.iter().enumerate() {
        let expected = format!("EV-{:03}", index + 1);
        let id = event
            .get("id")
            .and_then(Value::as_str)
            .ok_or("E14 taxonomy event ID missing")?;
        if id != expected {
            return Err(format!(
                "expected ordered E14 taxonomy ID {expected}; found {id}"
            ));
        }
        if event.get("implementation_status").and_then(Value::as_str)
            != Some("SPECIFIED_NOT_IMPLEMENTED")
            || event.get("execution_status").and_then(Value::as_str) != Some("NOT_RUN")
        {
            return Err(format!(
                "{id} must remain explicitly unimplemented and not run"
            ));
        }
        if event
            .get("canonical_mapping_status")
            .and_then(Value::as_str)
            != Some("UNMAPPED")
            || !event.get("canonical_event_id").is_some_and(Value::is_null)
            || !event
                .get("canonical_mapping_evidence")
                .is_some_and(Value::is_null)
        {
            return Err(format!(
                "{id} cannot claim an unreviewed canonical event mapping"
            ));
        }
    }
    let graph_bytes = fs::read(root.join(E14_GRAPH_PATH))
        .map_err(|e| format!("cannot read E14 taxonomy relation graph: {e}"))?;
    let graph: Value = serde_json::from_slice(&graph_bytes)
        .map_err(|e| format!("invalid E14 taxonomy graph JSON: {e}"))?;
    if graph.get("graph_role").and_then(Value::as_str)
        != Some("E14_TAXONOMY_RELATION_VIEW_NOT_CANONICAL_EVENT_DEPENDENCY_AUTHORITY")
    {
        return Err("E14 graph must remain a taxonomy relation view".into());
    }
    let nodes = graph
        .get("nodes")
        .and_then(Value::as_array)
        .ok_or("E14 graph nodes missing")?;
    if nodes.len() != 160 {
        return Err("E14 graph must contain 160 taxonomy nodes".into());
    }
    let expected_nodes: BTreeSet<String> = (1..=160).map(|n| format!("EV-{n:03}")).collect();
    let actual_nodes: BTreeSet<String> = nodes
        .iter()
        .filter_map(Value::as_str)
        .map(str::to_owned)
        .collect();
    if actual_nodes != expected_nodes || nodes.len() != actual_nodes.len() {
        return Err("E14 graph nodes must be exactly EV-001..EV-160 without duplicates".into());
    }
    for edge in graph
        .get("edges")
        .and_then(Value::as_array)
        .ok_or("E14 graph edges missing")?
    {
        let from = edge
            .get("from")
            .and_then(Value::as_str)
            .ok_or("edge source missing")?;
        let to = edge
            .get("to")
            .and_then(Value::as_str)
            .ok_or("edge target missing")?;
        if !expected_nodes.contains(from) || !expected_nodes.contains(to) {
            return Err(format!(
                "E14 graph edge references unknown taxonomy node: {from} -> {to}"
            ));
        }
    }
    Ok(format!(
        "# E14 Taxonomy Overlay Audit\\n\\n- Entries: 160 (EV-001..EV-160)\\n- Canonical event mappings: 0 asserted\\n- Runtime handlers: not established by this audit\\n- Graph nodes: 160\\n- Graph edges: {}\\n\\nTaxonomy integrity only; canonical event identity, handler coverage, execution, E15 independence and TECT-X acceptance remain separate gates.\\n",
        graph.get("edges").and_then(Value::as_array).map_or(0, Vec::len)
    ))
}

pub fn init_task(root: &Path, id: &str, title: &str) -> Result<String, String> {
    if title.trim().is_empty() {
        return Err("task title required".into());
    }
    let dir = task_dir(root, id)?;
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let path = dir.join("task.json");
    if path.exists() {
        return Err(format!("task already exists: {id}"));
    }
    let head = git_head(root)?;
    let task = Task {
        schema: "imia.engineering_task.v1".into(),
        task_id: id.into(),
        title: title.trim().into(),
        created_at: now(),
        initial_commit: head.clone(),
    };
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)
        .map_err(|e| e.to_string())?;
    serde_json::to_writer_pretty(&mut file, &task).map_err(|e| e.to_string())?;
    file.write_all(b"\n").map_err(|e| e.to_string())?;
    file.sync_all().map_err(|e| e.to_string())?;
    append(
        root,
        id,
        "task_created",
        json!({"task_id":id,"title":title.trim(),"initial_commit":head}),
    )?;
    Ok(format!("Task {id} initialized at {head}; state PROPOSED."))
}

/// Append an observed E14 taxonomy occurrence to the existing task event journal.
/// This records detection metadata only; it does not execute a domain handler,
/// authenticate the caller, or authorize a TECT-X transition.
pub fn record_event(
    root: &Path,
    task_id: &str,
    event_id: &str,
    run_id: &str,
    trigger: &str,
    input_digest: &str,
    observation_status: &str,
) -> Result<String, String> {
    if !task_dir(root, task_id)?.join("task.json").exists() {
        return Err(format!("unknown task {task_id}"));
    }
    if event_id.len() != 6
        || !event_id.starts_with("EV-")
        || !event_id[3..].bytes().all(|b| b.is_ascii_digit())
        || event_id[3..]
            .parse::<u16>()
            .map_or(true, |n| !(1..=160).contains(&n))
    {
        return Err("event ID must be EV-001 through EV-160".into());
    }
    if run_id.trim().is_empty()
        || run_id.len() > 200
        || trigger.trim().is_empty()
        || trigger.len() > 4096
    {
        return Err("run ID and trigger are required and bounded".into());
    }
    if input_digest.len() != 64
        || !input_digest
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err("input digest must be a lowercase SHA-256 hex digest".into());
    }
    if !["DETECTED", "NOT_DETECTED", "INCONCLUSIVE", "NOT_RUN"].contains(&observation_status) {
        return Err("invalid observation status".into());
    }
    let overlay: Value = serde_json::from_slice(
        &fs::read(root.join(E14_OVERLAY_PATH))
            .map_err(|e| format!("cannot read E14 overlay: {e}"))?,
    )
    .map_err(|e| format!("invalid E14 overlay: {e}"))?;
    let row = overlay
        .get("scenarios")
        .and_then(Value::as_array)
        .and_then(|rows| {
            rows.iter()
                .find(|row| row.get("id").and_then(Value::as_str) == Some(event_id))
        })
        .ok_or_else(|| format!("event {event_id} is not registered in the E14 taxonomy overlay"))?;
    let source_sha = git_head(root)?;
    let occurrence_id =
        hash(format!("{event_id}|{run_id}|{source_sha}|{input_digest}|{trigger}").as_bytes());
    let payload = json!({
        "occurrence_id": occurrence_id,
        "event_id": event_id,
        "domain_code": row.get("domain").and_then(Value::as_str).unwrap_or("UNKNOWN"),
        "event_class": row.get("category").and_then(Value::as_str).unwrap_or("UNKNOWN"),
        "event_title": row.get("title").and_then(Value::as_str).unwrap_or("UNKNOWN"),
        "source_sha": source_sha,
        "run_id": run_id,
        "agent_identity": "UNAUTHENTICATED_CALLER",
        "trigger": trigger,
        "input_digest": input_digest,
        "diagnosis": null,
        "action": "RECORDED_ONLY_NO_HANDLER_DISPATCH",
        "handler_result": "NOT_RUN",
        "observation_status": observation_status,
        "test_references": [],
        "artifact_references": [],
        "parent_event_id": null,
        "invalidated_evidence": [],
        "tect_x_disposition": row.get("tect_x").and_then(Value::as_str).unwrap_or("BLOCK"),
        "human_approval": null,
        "recovery_checkpoint": null
    });
    let digest = append(root, task_id, "eventuality_observed", payload)?;
    Ok(format!("Event {event_id} appended to the existing task journal; event digest {digest}; handler NOT_RUN; caller unauthenticated."))
}

pub fn record_evidence(
    root: &Path,
    task_id: &str,
    evidence_id: &str,
    kind: &str,
    commit: &str,
    reference: &str,
    result: &str,
) -> Result<String, String> {
    if !valid_id(evidence_id) || !valid_id(kind) {
        return Err("invalid evidence ID or kind".into());
    }
    if !valid_sha(commit) {
        return Err("evidence must bind to a lowercase 40-character commit SHA".into());
    }
    let object = format!("{commit}^{{commit}}");
    let exists = Command::new("git")
        .args(["cat-file", "-e", &object])
        .current_dir(root)
        .status()
        .map_err(|e| format!("cannot verify evidence commit object: {e}"))?;
    if !exists.success() {
        return Err("evidence commit is not present in this checkout".into());
    }
    if reference.trim().is_empty() || reference.len() > 4096 {
        return Err("evidence reference required (max 4096 bytes)".into());
    }
    if !["PASS", "FAIL", "INCONCLUSIVE", "BLOCKED"].contains(&result) {
        return Err("invalid evidence result".into());
    }
    if !task_dir(root, task_id)?.join("task.json").exists() {
        return Err(format!("unknown task {task_id}"));
    }
    let rows = read_log(&log_path(root, task_id)?)?;
    if evidence(&rows).iter().any(|e| e.evidence_id == evidence_id) {
        return Err("duplicate evidence ID".into());
    }
    let record = Evidence {
        evidence_id: evidence_id.into(),
        kind: kind.into(),
        commit_sha: commit.into(),
        reference: reference.into(),
        result: result.into(),
        recorded_at: now(),
    };
    let digest = append(
        root,
        task_id,
        "evidence_recorded",
        serde_json::to_value(record).map_err(|e| e.to_string())?,
    )?;
    Ok(format!("Evidence recorded; event digest {digest}."))
}

pub fn transition(root: &Path, task_id: &str, to: &str, reason: &str) -> Result<String, String> {
    if !task_dir(root, task_id)?.join("task.json").exists() {
        return Err(format!("unknown task {task_id}"));
    }
    if reason.trim().is_empty() {
        return Err("transition reason required".into());
    }
    let rows = read_log(&log_path(root, task_id)?)?;
    let from = state(&rows);
    if !allowed(&from, to) {
        return Err(format!("transition not allowed: {from} -> {to}"));
    }
    let records = evidence(&rows);
    let head = git_head(root)?;
    match to {
        "SUPPORTED" if !records.iter().any(|e| e.result == "PASS" && e.commit_sha == head) =>
            return Err("SUPPORTED requires PASS evidence for current HEAD".into()),
        "REPRODUCED" if !has_evidence(&records, "independent_reproduction", &head) =>
            return Err("REPRODUCED requires independent_reproduction PASS for current HEAD".into()),
        "VALIDATED" if !has_evidence(&records, "verification", &head) || !has_evidence(&records, "independent_reproduction", &head) =>
            return Err("VALIDATED requires verification and independent reproduction PASS for current HEAD".into()),
        "STABLE" if !has_evidence(&records, "adversarial", &head) || !has_evidence(&records, "recovery", &head) =>
            return Err("STABLE requires adversarial and recovery PASS for current HEAD".into()),
        "ASSURED" if !has_evidence(&records, "human_approval", &head) =>
            return Err("ASSURED requires explicit human_approval PASS for current HEAD".into()),
        _ => {}
    }
    let digest = append(
        root,
        task_id,
        "governance_transition",
        json!({
            "from":from,"to":to,"reason":reason.trim(),"commit_sha":head,
            "evidence_ids":records.iter().filter(|e| e.result == "PASS").map(|e| e.evidence_id.clone()).collect::<Vec<_>>()
        }),
    )?;
    Ok(format!("Governance {from} -> {to}; event digest {digest}."))
}

pub fn status(root: &Path, task_id: &str) -> Result<String, String> {
    let dir = task_dir(root, task_id)?;
    let task: Task = serde_json::from_slice(
        &fs::read(dir.join("task.json"))
            .map_err(|e| format!("unknown task or unreadable task record: {e}"))?,
    )
    .map_err(|e| format!("invalid task record: {e}"))?;
    let rows = read_log(&log_path(root, task_id)?)?;
    let created = rows.first().ok_or("task event journal is empty")?;
    if created.body.event_type != "task_created"
        || created.body.payload.get("task_id").and_then(Value::as_str)
            != Some(task.task_id.as_str())
        || created.body.payload.get("title").and_then(Value::as_str) != Some(task.title.as_str())
        || created
            .body
            .payload
            .get("initial_commit")
            .and_then(Value::as_str)
            != Some(task.initial_commit.as_str())
    {
        return Err("task.json does not match the immutable task-created journal event".into());
    }
    let records = evidence(&rows);
    let latest_evidence_at = records.iter().map(|e| e.recorded_at).max().unwrap_or(0);
    let referenced_evidence = records.iter().filter(|e| !e.reference.is_empty()).count();
    Ok(format!("Task: {}\nTitle: {}\nSchema: {}\nCreated at (Unix): {}\nInitial commit: {}\nState: {}\nEvents: {}\nEvidence: {}\nEvidence references: {}\nLatest evidence (Unix): {}\nPASS: {}\nFAIL: {}\nEvent log: hash-chain verified\n",
        task.task_id, task.title, task.schema, task.created_at, task.initial_commit, state(&rows), rows.len(), records.len(),
        referenced_evidence, latest_evidence_at,
        records.iter().filter(|e| e.result == "PASS").count(), records.iter().filter(|e| e.result == "FAIL").count()))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rejects_path_traversal_ids() {
        assert!(!valid_id("../escape"));
        assert!(!valid_id("/tmp/x"));
        assert!(valid_id("r25-task-1"));
    }
    #[test]
    fn transition_graph_blocks_skips_and_reentry() {
        assert!(allowed("PROPOSED", "UNDER_REVIEW"));
        assert!(!allowed("PROPOSED", "ASSURED"));
        assert!(!allowed("ASSURED", "SUPPORTED"));
        assert!(allowed("ASSURED", "REVOKED"));
    }
    #[test]
    fn evidence_is_bound_to_exact_commit() {
        let e = Evidence {
            evidence_id: "e1".into(),
            kind: "verification".into(),
            commit_sha: "a".repeat(40),
            reference: "run/1".into(),
            result: "PASS".into(),
            recorded_at: 1,
        };
        assert!(has_evidence(
            std::slice::from_ref(&e),
            "verification",
            &"a".repeat(40)
        ));
        assert!(!has_evidence(&[e], "verification", &"b".repeat(40)));
    }
    #[test]
    fn event_hash_detects_payload_tampering() {
        let body = Body {
            sequence: 0,
            previous_digest: "0".repeat(64),
            event_type: "task_created".into(),
            occurred_at: 1,
            payload: json!({"task":"a"}),
        };
        let digest = hash(&serde_json::to_vec(&body).unwrap());
        let mut changed = body;
        changed.payload = json!({"task":"b"});
        assert_ne!(digest, hash(&serde_json::to_vec(&changed).unwrap()));
    }
    #[test]
    fn e14_taxonomy_overlay_audit_accepts_unmapped_non_authoritative_view() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let report = e14_taxonomy_audit(&root).expect("E14 overlay should pass structural audit");
        assert!(report.contains("Entries: 160"));
        assert!(report.contains("Canonical event mappings: 0 asserted"));
    }

    #[test]
    fn e14_event_recording_uses_existing_task_journal_without_claiming_handler_execution() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let task_id = format!("e14-event-test-{}-{}", std::process::id(), now());
        init_task(&root, &task_id, "E14 event journal regression").unwrap();
        let result = record_event(
            &root,
            &task_id,
            "EV-001",
            "test-run",
            "test trigger",
            &"a".repeat(64),
            "DETECTED",
        )
        .unwrap();
        assert!(result.contains("handler NOT_RUN"));
        let rows = read_log(&log_path(&root, &task_id).unwrap()).unwrap();
        let event = rows
            .iter()
            .find(|row| row.body.event_type == "eventuality_observed")
            .unwrap();
        assert_eq!(
            event.body.payload["agent_identity"],
            "UNAUTHENTICATED_CALLER"
        );
        assert_eq!(
            event.body.payload["action"],
            "RECORDED_ONLY_NO_HANDLER_DISPATCH"
        );
        assert_eq!(event.body.payload["observation_status"], "DETECTED");
        assert!(record_event(
            &root,
            &task_id,
            "EV-001",
            "test-run",
            "test trigger",
            &"a".repeat(64),
            "DETECTED"
        )
        .is_err());
        assert!(record_event(
            &root,
            &task_id,
            "EV-999",
            "test-run",
            "bad event",
            &"a".repeat(64),
            "DETECTED"
        )
        .is_err());
        assert!(record_event(
            &root,
            &task_id,
            "EV-001",
            "test-run",
            "bad digest",
            "bad",
            "DETECTED"
        )
        .is_err());
        fs::remove_dir_all(task_dir(&root, &task_id).unwrap()).unwrap();
    }

    #[test]
    fn canonical_registry_audit_accepts_repository_inventory() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let report = catalog_audit(&root).expect("canonical registry should pass structural audit");
        assert!(report.contains("Events: 160"));
        assert!(report.contains("detection"));
    }
    #[test]
    fn append_and_read_verify_task_event_chain() {
        let root =
            std::env::temp_dir().join(format!("imia-agent-{}-{}", std::process::id(), now()));
        fs::create_dir_all(&root).unwrap();
        let task_id = "journal-test";
        append(&root, task_id, "task_created", json!({"task_id":task_id})).unwrap();
        let path = log_path(&root, task_id).unwrap();
        let rows = read_log(&path).unwrap();
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].body.event_type, "task_created");
        fs::write(&path, "{broken-json}\\n").unwrap();
        assert!(read_log(&path).is_err());
        fs::remove_dir_all(root).unwrap();
    }
}
