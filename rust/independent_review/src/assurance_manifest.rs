//! Cross-language assurance manifest contract. This validates evidence labels
//! and references; it does not validate scientific truth or authenticate evidence.
use serde_json::Value;
const SCHEMA: &str = "imia.three_language_assurance.v1";
fn object<'a>(v: &'a Value, k: &str) -> Result<&'a Value, String> { v.get(k).ok_or_else(|| format!("missing field: {k}")) }
fn string<'a>(v: &'a Value, k: &str) -> Result<&'a str, String> { object(v,k)?.as_str().filter(|s| !s.trim().is_empty()).ok_or_else(|| format!("missing or empty string: {k}")) }
fn digest(s: &str) -> bool { s.len()==64 && s.bytes().all(|b| b.is_ascii_hexdigit()) }
fn require_digest(v:&Value,k:&str)->Result<(),String>{if digest(string(v,k)?){Ok(())}else{Err(format!("{k} must be a 64-character SHA-256 hex digest"))}}
fn one_of(s:&str, allowed:&[&str], field:&str)->Result<(),String>{if allowed.contains(&s){Ok(())}else{Err(format!("invalid {field}: {s}"))}}
pub fn validate_assurance_manifest(doc:&Value)->Result<(),String>{
 if string(doc,"schema")? != SCHEMA{return Err("unsupported assurance manifest schema".into())}
 string(doc,"run_id")?;
 let commit=string(doc,"source_commit")?;
 if commit.len()!=40 || !commit.bytes().all(|b|b.is_ascii_hexdigit()&&!b.is_ascii_uppercase()){return Err("source_commit must be a full lowercase 40-character Git SHA".into())}
 let layers=object(doc,"layers")?;
 let py=object(layers,"python")?; let ps=string(py,"state")?; one_of(ps,&["PASSED","FAILED","NOT_RUN"],"python.state")?;
 if ps=="PASSED"{string(py,"artifact")?;require_digest(py,"evidence_sha256")?}
 let rust=object(layers,"rust")?;let rs=string(rust,"state")?;one_of(rs,&["PASSED","FAILED","NOT_RUN"],"rust.state")?;
 if rs=="PASSED"{string(rust,"artifact")?;require_digest(rust,"evidence_sha256")?}
 let lean=object(layers,"lean")?;let ls=string(lean,"state")?;one_of(ls,&["NOT_RUN","FAILED","BUILD_PASSED","KERNEL_CHECKED"],"lean.state")?;
 let mut theorem_ids:Vec<&str>=Vec::new();
 if ls=="BUILD_PASSED"||ls=="KERNEL_CHECKED"{
  string(lean,"toolchain")?;string(lean,"target")?;require_digest(lean,"evidence_sha256")?;
  let ids=object(lean,"theorem_ids")?.as_array().ok_or("lean.theorem_ids must be an array")?;
  for item in ids{let id=item.as_str().filter(|s|!s.trim().is_empty()).ok_or("Lean theorem IDs must be non-empty strings")?;if theorem_ids.contains(&id){return Err(format!("duplicate Lean theorem identifier: {id}"))}theorem_ids.push(id)}
  if ls=="KERNEL_CHECKED"&&theorem_ids.is_empty(){return Err("KERNEL_CHECKED requires at least one theorem identifier".into())}
 }
 let claims=object(doc,"claims")?.as_array().ok_or("claims must be an array")?;
 let mut claim_ids:Vec<&str>=Vec::new();
 for claim in claims{
  let id=string(claim,"claim_id")?;if claim_ids.contains(&id){return Err(format!("duplicate claim_id: {id}"))}claim_ids.push(id);
  let level=string(claim,"evidence_level")?;one_of(level,&["EXPERIMENTAL","IMPLEMENTED","FORMALLY_SPECIFIED","FORMALLY_VERIFIED"],"claim.evidence_level")?;
  match level{
   "EXPERIMENTAL" if ps!="PASSED"=>return Err(format!("claim {id} requires PASSED Python evidence")),
   "IMPLEMENTED" if rs!="PASSED"=>return Err(format!("claim {id} requires PASSED Rust evidence")),
   "FORMALLY_SPECIFIED"|"FORMALLY_VERIFIED"=>{
    let theorem=string(claim,"theorem_id")?;if !theorem_ids.contains(&theorem){return Err(format!("claim {id} references an unregistered Lean theorem"))}
    if level=="FORMALLY_VERIFIED"&&ls!="KERNEL_CHECKED"{return Err(format!("claim {id} requires KERNEL_CHECKED Lean evidence"))}
   },_=>{}
  }
 }
 Ok(())
}
#[cfg(test)] mod tests{
 use super::*;use serde_json::json;
 fn manifest()->Value{json!({"schema":SCHEMA,"run_id":"run-001","source_commit":"a".repeat(40),"layers":{"python":{"state":"PASSED","artifact":"py.json","evidence_sha256":"b".repeat(64)},"rust":{"state":"PASSED","artifact":"rs.json","evidence_sha256":"c".repeat(64)},"lean":{"state":"KERNEL_CHECKED","toolchain":"leanprover/lean4:v4.37.1","target":"IMIA","evidence_sha256":"d".repeat(64),"theorem_ids":["IMIA.LanguageBoundary.formal_verification_requires_kernel_checked"]}},"claims":[{"claim_id":"exp","evidence_level":"EXPERIMENTAL"},{"claim_id":"impl","evidence_level":"IMPLEMENTED"},{"claim_id":"thm","evidence_level":"FORMALLY_VERIFIED","theorem_id":"IMIA.LanguageBoundary.formal_verification_requires_kernel_checked"}]})}
 #[test]fn accepts_consistent_manifest(){assert!(validate_assurance_manifest(&manifest()).is_ok())}
 #[test]fn rejects_formal_claim_without_kernel_check(){let mut d=manifest();d["layers"]["lean"]["state"]=json!("BUILD_PASSED");assert!(validate_assurance_manifest(&d).unwrap_err().contains("KERNEL_CHECKED"))}
 #[test]fn rejects_unregistered_theorem(){let mut d=manifest();d["claims"][2]["theorem_id"]=json!("IMIA.Unknown.theorem");assert!(validate_assurance_manifest(&d).unwrap_err().contains("unregistered Lean theorem"))}
 #[test]fn rejects_experiment_without_python_evidence(){let mut d=manifest();d["layers"]["python"]["state"]=json!("NOT_RUN");assert!(validate_assurance_manifest(&d).unwrap_err().contains("Python evidence"))}
 #[test]fn rejects_implementation_without_rust_evidence(){let mut d=manifest();d["layers"]["rust"]["state"]=json!("FAILED");assert!(validate_assurance_manifest(&d).unwrap_err().contains("Rust evidence"))}
 #[test]fn rejects_duplicate_claims(){let mut d=manifest();d["claims"][1]["claim_id"]=json!("exp");assert!(validate_assurance_manifest(&d).unwrap_err().contains("duplicate claim_id"))}
}
