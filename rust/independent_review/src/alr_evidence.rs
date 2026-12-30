//! Separately implemented Rust verifier for IMIA-ALR software evidence bundles.
//! This checks deterministic structure and digests only; it cannot authenticate origin
//! or establish scientific truth, physical measurements, or independent reproduction.
use serde_json::{Map, Value};
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

const SCHEMA: &str = "imia.alr-evidence-bundle/1.0";
const SIM_SCHEMA: &str = "imia.alr-closed-loop/1.0";

fn canonical_json(value: &Value) -> Result<String, String> {
    // Match Python's json.dumps(..., ensure_ascii=False) contract: compact,
    // key-sorted JSON with non-ASCII Unicode emitted as UTF-8.
    serde_json::to_string(value).map_err(|e| format!("canonical JSON: {e}"))
}

#[rustfmt::skip]
fn digest(value: &Value) -> Result<String, String> {
    let canonical = canonical_json(value)?;
    Ok(format!("{:x}", Sha256::digest(canonical.as_bytes())))
}
#[rustfmt::skip]
fn obj<'a>(v: &'a Value, key: &str) -> Result<&'a Value, String> {
    v.get(key).ok_or_else(|| format!("missing field: {key}"))
}
#[rustfmt::skip]
fn str_field<'a>(v: &'a Value, key: &str) -> Result<&'a str, String> {
    obj(v, key)?.as_str().filter(|s| !s.trim().is_empty())
        .ok_or_else(|| format!("{key} must be a non-empty string"))
}
#[rustfmt::skip]
fn is_true(v: &Value, key: &str) -> bool { v.get(key).and_then(Value::as_bool) == Some(true) }
#[rustfmt::skip]
fn payload(bundle: &Value) -> Result<Value, String> {
    let mut map = Map::new();
    for key in ["schema", "created_at", "experiment_spec", "execution_result", "provenance"] {
        map.insert(key.to_owned(), obj(bundle, key)?.clone());
    }
    Ok(Value::Object(map))
}
#[rustfmt::skip]
fn event_payload(event: &Value) -> Result<Value, String> {
    let mut map = event.as_object().cloned().ok_or("ledger event must be an object")?;
    map.remove("event_digest").ok_or("ledger event missing event_digest")?;
    Ok(Value::Object(map))
}
#[rustfmt::skip]
fn allowed(from: &str, to: &str) -> bool {
    matches!((from,to),
        ("CREATED","PREFLIGHT"|"ABORTED") |
        ("PREFLIGHT","READY"|"FAILED"|"ABORTED") |
        ("READY","RUNNING"|"ABORTED") |
        ("RUNNING","PAUSED"|"COMPLETED"|"FAILED"|"ABORTED") |
        ("PAUSED","RUNNING"|"FAILED"|"ABORTED"))
}
#[rustfmt::skip]
fn verify_ledger(events: &Value) -> Result<String, String> {
    let rows = events.as_array().ok_or("ledger must be an array")?;
    let mut previous = "GENESIS".to_owned();
    let mut state = "CREATED".to_owned();
    for (i, event) in rows.iter().enumerate() {
        if event.get("sequence").and_then(Value::as_u64) != Some((i+1) as u64) {
            return Err(format!("ledger event {} sequence mismatch", i+1));
        }
        if event.get("previous_digest").and_then(Value::as_str) != Some(previous.as_str()) {
            return Err(format!("ledger event {} previous digest mismatch", i+1));
        }
        let from = str_field(event, "from")?;
        let to = str_field(event, "to")?;
        if from != state || !allowed(from, to) {
            return Err(format!("ledger event {} invalid state transition", i+1));
        }
        let claimed = str_field(event, "event_digest")?;
        let actual = digest(&event_payload(event)?)?;
        if claimed != actual { return Err(format!("ledger event {} digest mismatch", i+1)); }
        previous = claimed.to_owned();
        state = to.to_owned();
    }
    Ok(state)
}

/// Recompute the content digest over the exact evidence payload fields.
#[rustfmt::skip]
pub fn evidence_content_digest(bundle: &Value) -> Result<String, String> {
    digest(&payload(bundle)?)
}

/// Verify a Python-produced ALR evidence bundle using a separate Rust implementation.
#[rustfmt::skip]
pub fn verify_alr_evidence_bundle(bundle: &Value) -> Result<Value, String> {
    if str_field(bundle, "schema")? != SCHEMA { return Err("unsupported evidence schema".into()); }
    str_field(bundle, "created_at")?;
    if !obj(bundle, "provenance")?.is_object() { return Err("provenance must be an object".into()); }
    let expected = str_field(bundle, "content_digest")?;
    if expected != digest(&payload(bundle)?)? { return Err("bundle content digest mismatch".into()); }

    let spec = obj(bundle, "experiment_spec")?;
    str_field(spec, "experiment_id")?;
    let samples = obj(spec, "sample_ids")?.as_array().ok_or("sample_ids must be an array")?;
    let sample_ids: BTreeSet<&str> = samples.iter().map(|v| v.as_str().ok_or("sample IDs must be strings"))
        .collect::<Result<_,_>>()?;
    if sample_ids.is_empty() { return Err("sample_ids must not be empty".into()); }

    let result = obj(bundle, "execution_result")?;
    if str_field(result, "schema")? != SIM_SCHEMA { return Err("execution result schema mismatch".into()); }
    if str_field(result, "execution_mode")? != "simulation" || !is_true(result, "synthetic") {
        return Err("only explicitly synthetic simulation results are accepted".into());
    }
    let status = str_field(result, "status")?;
    if !["ELIGIBLE_FOR_HUMAN_REVIEW","INCONCLUSIVE_OR_SUSPENDED"].contains(&status) {
        return Err("unsupported execution status".into());
    }
    let gate = obj(result, "claim_gate")?;
    if gate.get("scientific_claim_promoted").and_then(Value::as_bool) != Some(false) {
        return Err("scientific claim promotion is prohibited".into());
    }
    let iterations = obj(result, "iterations")?.as_array().ok_or("iterations must be an array")?;
    if iterations.is_empty() { return Err("iterations must not be empty".into()); }
    let mut measurement_count = 0usize;
    for (i, iteration) in iterations.iter().enumerate() {
        if str_field(iteration, "execution_mode")? != "simulation" || !is_true(iteration,"synthetic") {
            return Err(format!("iteration {} is not synthetic simulation", i+1));
        }
        if str_field(iteration, "disposition")? != "COMPLETED_SIMULATION" {
            return Err(format!("iteration {} did not complete", i+1));
        }
        if !matches!(obj(iteration, "anomalies")?.as_array(), Some(anomalies) if anomalies.is_empty()) {
            return Err(format!("iteration {} contains anomalies", i+1));
        }
        let monitoring = obj(iteration,"monitoring")?.as_array().ok_or("monitoring must be an array")?;
        if monitoring.is_empty() || monitoring.iter().any(|m| m.get("status").and_then(Value::as_str) != Some("SAFE_TO_CONTINUE")) {
            return Err(format!("iteration {} lacks safe monitoring", i+1));
        }
        let raw = obj(iteration,"result")?;
        if str_field(raw,"execution_mode")? != "simulation" || !is_true(raw,"synthetic") {
            return Err(format!("iteration {} result is not synthetic", i+1));
        }
        let replay = obj(iteration,"replay")?;
        if !is_true(replay,"reproduced") { return Err(format!("iteration {} replay not reproduced", i+1)); }
        let raw_digest = digest(raw)?;
        if str_field(replay,"replay_digest")? != raw_digest || str_field(replay,"expected_digest")? != raw_digest {
            return Err(format!("iteration {} replay digest mismatch", i+1));
        }
        let measurements = obj(raw,"measurements")?.as_array().ok_or("measurements must be an array")?;
        if measurements.is_empty() { return Err("measurements must not be empty".into()); }
        for m in measurements {
            if !is_true(m,"synthetic") || str_field(m,"status")? != "SYNTHETIC_SIMULATION_ONLY" {
                return Err("measurement synthetic marker missing".into());
            }
            let value = obj(m,"value")?.as_f64().ok_or("measurement value must be numeric")?;
            if !value.is_finite() { return Err("measurement value must be finite".into()); }
            str_field(m,"unit")?;
            let sample = str_field(m,"sample_id")?;
            if !sample_ids.contains(sample) { return Err("measurement sample is undeclared".into()); }
            measurement_count += 1;
        }
    }
    if measurement_count == 0 { return Err("no verifiable measurements".into()); }
    let ledger_state = verify_ledger(obj(result,"ledger")?)?;
    if obj(result,"ledger_verification")?.get("valid").and_then(Value::as_bool) != Some(true) {
        return Err("declared ledger verification is not valid".into());
    }
    if status == "ELIGIBLE_FOR_HUMAN_REVIEW"
        && (ledger_state != "COMPLETED"
            || str_field(gate, "status")? != "ELIGIBLE_FOR_HUMAN_REVIEW"
            || !is_true(result, "reproduction_passed")
            || !is_true(result, "anomaly_free"))
    {
        return Err("human-review eligibility gates are inconsistent".into());
    }
    Ok(serde_json::json!({
        "valid": true,
        "evidence_status": "SOFTWARE_EVIDENCE_VALIDATED_BY_RUST",
        "content_digest": expected,
        "measurement_count": measurement_count,
        "ledger_state": ledger_state,
        "limitations": [
            "Digest verification does not authenticate origin.",
            "Synthetic outputs are not physical measurements or scientific proof.",
            "This verifier is a separate implementation, not independent scientific reproduction.",
            "Human review remains mandatory."
        ]
    }))
}

#[cfg(test)]
#[rustfmt::skip]
mod tests {
    use super::*;
    fn event(sequence:u64, from:&str, to:&str, previous:&str) -> Value {
        let mut e = serde_json::json!({"sequence":sequence,"from":from,"to":to,
            "previous_digest":previous,"reason":"test"});
        let d = digest(&e).unwrap();
        e["event_digest"] = Value::String(d);
        e
    }
    fn fixture() -> Value {
        let e1 = event(1,"CREATED","PREFLIGHT","GENESIS");
        let d1 = e1["event_digest"].as_str().unwrap().to_owned();
        let e2 = event(2,"PREFLIGHT","READY",&d1);
        let d2 = e2["event_digest"].as_str().unwrap().to_owned();
        let e3 = event(3,"READY","RUNNING",&d2);
        let d3 = e3["event_digest"].as_str().unwrap().to_owned();
        let e4 = event(4,"RUNNING","COMPLETED",&d3);
        let raw = serde_json::json!({"schema":SIM_SCHEMA,"execution_mode":"simulation","synthetic":true,
            "measurements":[{"sample_id":"s1","value":3.0,"unit":"arb","synthetic":true,"status":"SYNTHETIC_SIMULATION_ONLY"}]});
        let rd = digest(&raw).unwrap();
        let iteration = serde_json::json!({"execution_mode":"simulation","synthetic":true,
            "disposition":"COMPLETED_SIMULATION","anomalies":[],"monitoring":[{"status":"SAFE_TO_CONTINUE"}],
            "result":raw,"replay":{"reproduced":true,"replay_digest":rd,"expected_digest":rd}});
        let mut b = serde_json::json!({"schema":SCHEMA,"created_at":"2026-12-29T00:00:00Z",
            "experiment_spec":{"experiment_id":"e1","sample_ids":["s1"]},
            "execution_result":{"schema":SIM_SCHEMA,"execution_mode":"simulation","synthetic":true,
                "status":"ELIGIBLE_FOR_HUMAN_REVIEW","claim_gate":{"scientific_claim_promoted":false,
                "status":"ELIGIBLE_FOR_HUMAN_REVIEW"},"iterations":[iteration],
                "ledger":[e1,e2,e3,e4],"ledger_verification":{"valid":true},
                "reproduction_passed":true,"anomaly_free":true},
            "provenance":{"source_kind":"synthetic"}});
        let d = digest(&payload(&b).unwrap()).unwrap();
        b["content_digest"] = Value::String(d);
        b
    }

    #[test]
    fn canonical_digest_matches_python_utf8_float_contract() {
        // SHA-256 of Python json.dumps(..., ensure_ascii=False) for
        // {"alpha":2.0,"omega":"Ω"}.
        let value = serde_json::json!({"alpha":2.0,"omega":"Ω"});
        assert_eq!(digest(&value).unwrap(),
            "6f4732aff7d727c3e805e59df82276f6d1843d8ded40c1ffc638bc457e75f377");
    }

    #[test]
    fn canonical_json_preserves_python_exponent_and_negative_zero_lexemes() {
        // Python 3.11 json.dumps(..., sort_keys=True, separators=(",", ":"),
        // ensure_ascii=False) emits these exact numeric tokens. serde_json's
        // arbitrary_precision feature must preserve them when parsing the
        // original JSON bytes before canonical key ordering.
        let raw = r#"{"exp_small":1e-06,"exp_tiny":1e-07,"large":1e+20,"negative_zero":-0.0,"unicode":"Ω"}"#;
        let value: Value = serde_json::from_str(raw).unwrap();
        let expected = r#"{"exp_small":1e-06,"exp_tiny":1e-07,"large":1e+20,"negative_zero":-0.0,"unicode":"Ω"}"#;
        assert_eq!(canonical_json(&value).unwrap(), expected);
        assert_eq!(
            digest(&value).unwrap(),
            "d07b929cfdfda86fc2753f84c19316c151c1ced947a265d927f6f07eedae1af8"
        );
    }
    #[test] fn accepts_valid_bundle() { assert!(verify_alr_evidence_bundle(&fixture()).is_ok()); }
    #[test] fn rejects_payload_tampering() {
        let mut b=fixture(); b["provenance"]["source_kind"]=Value::String("changed".into());
        assert!(verify_alr_evidence_bundle(&b).unwrap_err().contains("digest mismatch"));
    }
    #[test] fn rejects_physical_mode_even_after_digest_recomputed() {
        let mut b=fixture(); b["execution_result"]["execution_mode"]=Value::String("physical".into());
        let d=digest(&payload(&b).unwrap()).unwrap(); b["content_digest"]=Value::String(d);
        assert!(verify_alr_evidence_bundle(&b).is_err());
    }
    #[test] fn rejects_claim_promotion_even_after_digest_recomputed() {
        let mut b=fixture(); b["execution_result"]["claim_gate"]["scientific_claim_promoted"]=Value::Bool(true);
        let d=digest(&payload(&b).unwrap()).unwrap(); b["content_digest"]=Value::String(d);
        assert!(verify_alr_evidence_bundle(&b).is_err());
    }
    #[test] fn rejects_malformed_or_missing_measurement_binding() {
        let mut b=fixture(); b["execution_result"]["iterations"][0]["result"]["measurements"][0]["sample_id"]=Value::String("other".into());
        let d=digest(&payload(&b).unwrap()).unwrap(); b["content_digest"]=Value::String(d);
        assert!(verify_alr_evidence_bundle(&b).is_err());
    }
}
