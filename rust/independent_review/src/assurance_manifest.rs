//! Cross-language assurance manifest contract.
//! This validates evidence labels and references; it does not validate scientific truth
//! or authenticate evidence.
use serde_json::Value;

const SCHEMA: &str = "imia.three_language_assurance.v1";

fn object<'a>(value: &'a Value, key: &str) -> Result<&'a Value, String> {
    value
        .get(key)
        .ok_or_else(|| format!("missing field: {key}"))
}

fn string<'a>(value: &'a Value, key: &str) -> Result<&'a str, String> {
    object(value, key)?
        .as_str()
        .filter(|item| !item.trim().is_empty())
        .ok_or_else(|| format!("missing or empty string: {key}"))
}

fn digest(value: &str) -> bool {
    value.len() == 64 && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

fn require_digest(value: &Value, key: &str) -> Result<(), String> {
    if digest(string(value, key)?) {
        Ok(())
    } else {
        Err(format!("{key} must be a 64-character SHA-256 hex digest"))
    }
}

fn one_of(value: &str, allowed: &[&str], field: &str) -> Result<(), String> {
    if allowed.contains(&value) {
        Ok(())
    } else {
        Err(format!("invalid {field}: {value}"))
    }
}

/// Validate the versioned manifest and reject unsupported evidence promotion.
pub fn validate_assurance_manifest(document: &Value) -> Result<(), String> {
    if string(document, "schema")? != SCHEMA {
        return Err("unsupported assurance manifest schema".into());
    }
    string(document, "run_id")?;
    let commit = string(document, "source_commit")?;
    if commit.len() != 40
        || !commit
            .bytes()
            .all(|byte| byte.is_ascii_hexdigit() && !byte.is_ascii_uppercase())
    {
        return Err("source_commit must be a full lowercase 40-character Git SHA".into());
    }

    let layers = object(document, "layers")?;
    let python = object(layers, "python")?;
    let python_state = string(python, "state")?;
    one_of(
        python_state,
        &["PASSED", "FAILED", "NOT_RUN"],
        "python.state",
    )?;
    if python_state == "PASSED" {
        string(python, "artifact")?;
        require_digest(python, "evidence_sha256")?;
    }

    let rust = object(layers, "rust")?;
    let rust_state = string(rust, "state")?;
    one_of(rust_state, &["PASSED", "FAILED", "NOT_RUN"], "rust.state")?;
    if rust_state == "PASSED" {
        string(rust, "artifact")?;
        require_digest(rust, "evidence_sha256")?;
    }

    let lean = object(layers, "lean")?;
    let lean_state = string(lean, "state")?;
    one_of(
        lean_state,
        &["NOT_RUN", "FAILED", "BUILD_PASSED", "KERNEL_CHECKED"],
        "lean.state",
    )?;
    let mut theorem_ids: Vec<&str> = Vec::new();
    if lean_state == "BUILD_PASSED" || lean_state == "KERNEL_CHECKED" {
        string(lean, "toolchain")?;
        string(lean, "target")?;
        require_digest(lean, "evidence_sha256")?;
        let ids = object(lean, "theorem_ids")?
            .as_array()
            .ok_or("lean.theorem_ids must be an array")?;
        for item in ids {
            let id = item
                .as_str()
                .filter(|value| !value.trim().is_empty())
                .ok_or("Lean theorem IDs must be non-empty strings")?;
            if theorem_ids.contains(&id) {
                return Err(format!("duplicate Lean theorem identifier: {id}"));
            }
            theorem_ids.push(id);
        }
        if lean_state == "KERNEL_CHECKED" && theorem_ids.is_empty() {
            return Err("KERNEL_CHECKED requires at least one theorem identifier".into());
        }
    }

    let claims = object(document, "claims")?
        .as_array()
        .ok_or("claims must be an array")?;
    let mut claim_ids: Vec<&str> = Vec::new();
    for claim in claims {
        let id = string(claim, "claim_id")?;
        if claim_ids.contains(&id) {
            return Err(format!("duplicate claim_id: {id}"));
        }
        claim_ids.push(id);
        let level = string(claim, "evidence_level")?;
        one_of(
            level,
            &[
                "EXPERIMENTAL",
                "IMPLEMENTED",
                "FORMALLY_SPECIFIED",
                "FORMALLY_VERIFIED",
            ],
            "claim.evidence_level",
        )?;
        match level {
            "EXPERIMENTAL" if python_state != "PASSED" => {
                return Err(format!("claim {id} requires PASSED Python evidence"));
            }
            "IMPLEMENTED" if rust_state != "PASSED" => {
                return Err(format!("claim {id} requires PASSED Rust evidence"));
            }
            "FORMALLY_SPECIFIED" | "FORMALLY_VERIFIED" => {
                let theorem = string(claim, "theorem_id")?;
                if !theorem_ids.contains(&theorem) {
                    return Err(format!(
                        "claim {id} references an unregistered Lean theorem"
                    ));
                }
                if level == "FORMALLY_VERIFIED" && lean_state != "KERNEL_CHECKED" {
                    return Err(format!(
                        "claim {id} requires KERNEL_CHECKED Lean evidence"
                    ));
                }
            }
            _ => {}
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn manifest() -> Value {
        json!({
            "schema": SCHEMA,
            "run_id": "run-001",
            "source_commit": "a".repeat(40),
            "layers": {
                "python": {
                    "state": "PASSED",
                    "artifact": "py.json",
                    "evidence_sha256": "b".repeat(64)
                },
                "rust": {
                    "state": "PASSED",
                    "artifact": "rs.json",
                    "evidence_sha256": "c".repeat(64)
                },
                "lean": {
                    "state": "KERNEL_CHECKED",
                    "toolchain": "leanprover/lean4:v4.37.1",
                    "target": "IMIA",
                    "evidence_sha256": "d".repeat(64),
                    "theorem_ids": [
                        "IMIA.LanguageBoundary.formal_verification_requires_kernel_checked"
                    ]
                }
            },
            "claims": [
                {"claim_id": "exp", "evidence_level": "EXPERIMENTAL"},
                {"claim_id": "impl", "evidence_level": "IMPLEMENTED"},
                {
                    "claim_id": "thm",
                    "evidence_level": "FORMALLY_VERIFIED",
                    "theorem_id":
                        "IMIA.LanguageBoundary.formal_verification_requires_kernel_checked"
                }
            ]
        })
    }

    #[test]
    fn accepts_consistent_manifest() {
        assert!(validate_assurance_manifest(&manifest()).is_ok());
    }

    #[test]
    fn rejects_formal_claim_without_kernel_check() {
        let mut document = manifest();
        document["layers"]["lean"]["state"] = json!("BUILD_PASSED");
        assert!(
            validate_assurance_manifest(&document)
                .unwrap_err()
                .contains("KERNEL_CHECKED")
        );
    }

    #[test]
    fn rejects_unregistered_theorem() {
        let mut document = manifest();
        document["claims"][2]["theorem_id"] = json!("IMIA.Unknown.theorem");
        assert!(
            validate_assurance_manifest(&document)
                .unwrap_err()
                .contains("unregistered Lean theorem")
        );
    }

    #[test]
    fn rejects_experiment_without_python_evidence() {
        let mut document = manifest();
        document["layers"]["python"]["state"] = json!("NOT_RUN");
        assert!(
            validate_assurance_manifest(&document)
                .unwrap_err()
                .contains("Python evidence")
        );
    }

    #[test]
    fn rejects_implementation_without_rust_evidence() {
        let mut document = manifest();
        document["layers"]["rust"]["state"] = json!("FAILED");
        assert!(
            validate_assurance_manifest(&document)
                .unwrap_err()
                .contains("Rust evidence")
        );
    }

    #[test]
    fn rejects_duplicate_claims() {
        let mut document = manifest();
        document["claims"][1]["claim_id"] = json!("exp");
        assert!(
            validate_assurance_manifest(&document)
                .unwrap_err()
                .contains("duplicate claim_id")
        );
    }
}
