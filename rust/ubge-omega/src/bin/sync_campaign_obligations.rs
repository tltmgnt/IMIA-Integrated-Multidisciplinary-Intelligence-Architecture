use serde_json::{json, Value};
use std::{
    collections::BTreeSet,
    error::Error,
    fs,
    path::{Path, PathBuf},
    process::Command,
};

use ubge_omega::campaigns::{campaign_profiles, CampaignProfile};

const REGISTRY: &str = "research/paper1/campaigns.json";
const LEDGER_DIR: &str = "research/paper1/obligations";
const OUTPUT_DIR: &str = "research/paper1/ubge-obligations";

fn slug_for_registry_id(id: &str) -> Option<&'static str> {
    match id {
        "P1-RH" => Some("riemann-hypothesis"),
        "P1-PNP" => Some("p-vs-np"),
        "P1-NS" => Some("navier-stokes"),
        "P1-YM" => Some("yang-mills-mass-gap"),
        "P1-BSD" => Some("birch-swinnerton-dyer"),
        "P1-HODGE" => Some("hodge-conjecture"),
        _ => None,
    }
}

fn profile_for_slug(slug: &str) -> Option<&'static CampaignProfile> {
    campaign_profiles().iter().find(|p| p.id.as_str() == slug)
}

fn required_string<'a>(value: &'a Value, key: &str) -> Result<&'a str, Box<dyn Error>> {
    value
        .get(key)
        .and_then(Value::as_str)
        .filter(|s| !s.trim().is_empty())
        .ok_or_else(|| format!("missing non-empty string field: {key}").into())
}

fn lean_intake(
    slug: &str,
    name: &str,
    specs: &[String],
    questions: &[String],
    ledger_id: &str,
) -> String {
    let mut lines = vec![
        "-- IMIA UBGE-Ω generated campaign obligation intake.".to_string(),
        "-- NOT A THEOREM, NOT A PROOF, AND NOT A LEAN VERIFICATION RESULT.".to_string(),
        format!("-- Campaign: {slug}"),
        format!("-- Name: {name}"),
        format!("-- Existing review-only ledger: {ledger_id}"),
        "-- Exact target transcription and independent review remain separate obligations."
            .to_string(),
        "-- Required mathematical specifications:".to_string(),
    ];
    for item in specs {
        lines.push(format!("--   [ ] {}", item.replace(['\n', '\r'], " ")));
    }
    lines.push("-- Uniformity questions to resolve:".to_string());
    for item in questions {
        lines.push(format!("--   [ ] {}", item.replace(['\n', '\r'], " ")));
    }
    lines.push(
        "-- Add a theorem declaration only after the exact proposition is frozen and reviewed."
            .to_string(),
    );
    lines.join("\n") + "\n"
}

fn build_record(
    campaign: &Value,
    ledger: &Value,
    source_commit: &str,
) -> Result<(String, Value, String), Box<dyn Error>> {
    let registry_id = required_string(campaign, "campaign_id")?;
    let slug = slug_for_registry_id(registry_id)
        .ok_or_else(|| format!("unknown registry campaign id: {registry_id}"))?;
    let profile =
        profile_for_slug(slug).ok_or_else(|| format!("missing UBGE profile for {slug}"))?;
    if required_string(ledger, "schema")? != "imia.proof_obligation_ledger.v1" {
        return Err(format!("unsupported obligation ledger for {slug}").into());
    }
    if required_string(ledger, "status")? != "NOT_A_PROOF" {
        return Err(format!("ledger status must remain NOT_A_PROOF for {slug}").into());
    }
    let ledger_id = required_string(ledger, "campaign_id")?;
    let problem = required_string(campaign, "problem")?;
    let target = required_string(ledger, "official_target")?;
    let open_bridge = required_string(ledger, "open_bridge")?;
    let proof_obligations = ledger
        .get("proof_obligations")
        .and_then(Value::as_array)
        .ok_or("ledger proof_obligations must be an array")?;
    let falsification_tests = ledger
        .get("falsification_tests")
        .and_then(Value::as_array)
        .ok_or("ledger falsification_tests must be an array")?;
    let specs: Vec<String> = profile
        .specification_fields
        .iter()
        .map(|s| (*s).to_string())
        .collect();
    let questions: Vec<String> = profile
        .uniformity_questions
        .iter()
        .map(|s| (*s).to_string())
        .collect();
    let refs = [
        (
            "campaign_dossier",
            required_string(campaign, "dossier_path")?,
        ),
        (
            "mathematical_evidence",
            required_string(campaign, "mathematical_evidence_path")?,
        ),
        (
            "independent_reproduction",
            required_string(campaign, "independent_reproduction_path")?,
        ),
    ];
    let evidence_references: Vec<Value> = refs
        .iter()
        .map(|(role, path)| {
            json!({
                "role": role, "path": path, "resolution": "UNVERIFIED_REFERENCE_ONLY"
            })
        })
        .collect();
    let record = json!({
        "schema": "imia.ubge.campaign-obligation.v1",
        "campaign_id": slug,
        "registry_campaign_id": registry_id,
        "problem": problem,
        "source_registry": REGISTRY,
        "source_registry_schema": "imia.paper1.campaign-registry.v1",
        "source_commit": source_commit,
        "source_commit_scope": "canonical campaign registry and six W27.37 obligation ledgers",
        "source_obligation_ledger": ledger_id,
        "proof_status": "NOT_A_PROOF",
        "target_statement": {
            "text": target,
            "source": format!("{LEDGER_DIR}/{slug}.json"),
            "review_status": "NOT_INDEPENDENTLY_REVIEWED"
        },
        "campaign_scope": campaign.get("campaign_scope").and_then(Value::as_str).unwrap_or("UNSPECIFIED"),
        "open_bridge": open_bridge,
        "proof_obligations": proof_obligations,
        "falsification_tests": falsification_tests,
        "required_specifications": specs.clone(),
        "unresolved_specifications": specs,
        "uniformity_questions": questions,
        "evidence_references": evidence_references,
        "claim_promotion_authorized": false,
        "lean_intake_status": "COMMENT_ONLY_NOT_FORMALIZED"
    });
    let lean = lean_intake(slug, problem, &specs, &questions, ledger_id);
    Ok((slug.to_string(), record, lean))
}

const CAMPAIGN_SLUGS: [&str; 6] = [
    "riemann-hypothesis",
    "p-vs-np",
    "navier-stokes",
    "yang-mills-mass-gap",
    "birch-swinnerton-dyer",
    "hodge-conjecture",
];

fn git_output(args: &[&str]) -> Result<Vec<u8>, Box<dyn Error>> {
    let output = Command::new("git").args(args).output()?;
    if !output.status.success() {
        return Err(format!(
            "git {} failed: {}",
            args.join(" "),
            String::from_utf8_lossy(&output.stderr).trim()
        )
        .into());
    }
    Ok(output.stdout)
}

fn is_full_git_sha(value: &str) -> bool {
    value.len() == 40 && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

/// Generation pins current HEAD. In --check mode, read the stored pin so CI
/// can validate a merge checkout without rewriting the provenance value.
fn resolve_source_commit(check: bool) -> Result<String, Box<dyn Error>> {
    let commit = if check {
        let path = Path::new(OUTPUT_DIR).join("riemann-hypothesis.json");
        let record: Value = serde_json::from_slice(&fs::read(path)?)?;
        required_string(&record, "source_commit")?.to_string()
    } else {
        String::from_utf8(git_output(&["rev-parse", "HEAD"])?)?
            .trim()
            .to_string()
    };
    if !is_full_git_sha(&commit) {
        return Err(
            format!("source_commit must be a full 40-character Git SHA, got {commit:?}").into(),
        );
    }
    let object = format!("{commit}^{{commit}}");
    git_output(&["cat-file", "-e", &object])?;
    Ok(commit)
}

/// Ensure every declared source input is byte-identical to the pinned commit.
fn verify_source_snapshot(commit: &str) -> Result<(), Box<dyn Error>> {
    let mut paths = vec![REGISTRY.to_string()];
    paths.extend(
        CAMPAIGN_SLUGS
            .iter()
            .map(|slug| format!("{LEDGER_DIR}/{slug}.json")),
    );
    for path in paths {
        let object_path = format!("{commit}:{path}");
        let pinned = git_output(&["show", &object_path])?;
        let working = fs::read(&path)?;
        if pinned != working {
            return Err(format!("source input differs from pinned commit {commit}: {path}").into());
        }
    }
    Ok(())
}

fn run(check: bool) -> Result<(), Box<dyn Error>> {
    let registry_text = fs::read_to_string(REGISTRY)?;
    let registry: Value = serde_json::from_str(&registry_text)?;
    let campaigns = registry
        .get("campaigns")
        .and_then(Value::as_array)
        .ok_or("canonical campaign registry has no campaigns array")?;
    if campaigns.len() != 6 {
        return Err(format!(
            "expected exactly six registry campaigns, got {}",
            campaigns.len()
        )
        .into());
    }
    let source_commit = resolve_source_commit(check)?;
    verify_source_snapshot(&source_commit)?;
    let mut seen = BTreeSet::new();
    let output_dir = Path::new(OUTPUT_DIR);
    if !check {
        fs::create_dir_all(output_dir)?;
    }
    for campaign in campaigns {
        let registry_id = required_string(campaign, "campaign_id")?;
        let slug = slug_for_registry_id(registry_id)
            .ok_or_else(|| format!("unknown campaign id: {registry_id}"))?;
        if !seen.insert(slug) {
            return Err(format!("duplicate campaign: {slug}").into());
        }
        let ledger_path = PathBuf::from(LEDGER_DIR).join(format!("{slug}.json"));
        let ledger: Value = serde_json::from_slice(&fs::read(&ledger_path)?)?;
        let (slug, record, lean) = build_record(campaign, &ledger, &source_commit)?;
        let json_path = output_dir.join(format!("{slug}.json"));
        let lean_path = output_dir.join(format!("{slug}.lean"));
        let json_text = serde_json::to_string_pretty(&record)? + "\n";
        if check {
            let existing: Value = serde_json::from_str(&fs::read_to_string(&json_path)?)?;
            if required_string(&existing, "source_commit")? != source_commit {
                return Err(
                    format!("inconsistent source_commit in {}", json_path.display()).into(),
                );
            }
            if existing != record {
                return Err(
                    format!("stale or missing generated record: {}", json_path.display()).into(),
                );
            }
            if fs::read_to_string(&lean_path)? != lean {
                return Err(
                    format!("stale or missing Lean intake: {}", lean_path.display()).into(),
                );
            }
        } else {
            fs::write(&json_path, json_text)?;
            fs::write(&lean_path, lean)?;
        }
    }
    if seen.len() != 6 {
        return Err("registry campaign mapping is not one-to-one".into());
    }
    println!(
        "{} six UBGE campaign obligation records and comment-only Lean intakes",
        if check { "Validated" } else { "Generated" }
    );
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let check = std::env::args().any(|arg| arg == "--check");
    run(check)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn full_git_sha_validation_is_strict() {
        assert!(is_full_git_sha("5ff65dbfcd79c5bc610df4bcf5ce6d0f5b8c1a6c"));
        assert!(!is_full_git_sha("UNRECORDED"));
        assert!(!is_full_git_sha("1234"));
        assert!(!is_full_git_sha("g".repeat(40).as_str()));
    }

    #[test]
    fn registry_ids_map_to_six_unique_campaign_profiles() {
        let ids = ["P1-RH", "P1-PNP", "P1-NS", "P1-YM", "P1-BSD", "P1-HODGE"];
        let slugs: BTreeSet<_> = ids
            .iter()
            .map(|id| slug_for_registry_id(id).unwrap())
            .collect();
        assert_eq!(slugs.len(), 6);
        assert_eq!(campaign_profiles().len(), 6);
    }

    #[test]
    fn lean_intake_contains_only_comments_and_no_admitted_proof() {
        let text = lean_intake(
            "p-vs-np",
            "P versus NP",
            &["uniform model".into()],
            &["all input lengths".into()],
            "W27.37-P_VS_NP",
        );
        assert!(text.lines().all(|line| line.starts_with("--")));
        assert!(!text.contains("sorry"));
        assert!(text.contains("NOT A THEOREM"));
    }

    #[test]
    fn unknown_registry_id_is_rejected() {
        assert!(slug_for_registry_id("P1-UNKNOWN").is_none());
    }
}
