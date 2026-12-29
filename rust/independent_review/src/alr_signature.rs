//! Detached Ed25519 authentication for ALR evidence bundles.
//! The trusted public key must be supplied out-of-band by the verifier operator.
use ed25519_dalek::{Signature, Verifier, VerifyingKey};
use serde_json::Value;

use crate::alr_evidence::{evidence_content_digest, verify_alr_evidence_bundle};

fn decode_hex<const N: usize>(value: &str, label: &str) -> Result<[u8; N], String> {
    if value.len() != N * 2 {
        return Err(format!("{label} must contain exactly {} hex characters", N * 2));
    }
    let mut out = [0u8; N];
    for (i, byte) in out.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&value[i * 2..i * 2 + 2], 16)
            .map_err(|_| format!("{label} contains invalid hexadecimal"))?;
    }
    Ok(out)
}

/// Authenticate the exact canonical evidence digest with an externally trusted key.
pub fn verify_alr_evidence_signature(
    bundle: &Value,
    public_key_hex: &str,
    signature_hex: &str,
) -> Result<Value, String> {
    let bundle_verdict = verify_alr_evidence_bundle(bundle)?;
    let digest = evidence_content_digest(bundle)?;
    let key_bytes = decode_hex::<32>(public_key_hex, "public key")?;
    let signature_bytes = decode_hex::<64>(signature_hex, "signature")?;
    let key = VerifyingKey::from_bytes(&key_bytes)
        .map_err(|e| format!("invalid Ed25519 public key: {e}"))?;
    let signature = Signature::from_bytes(&signature_bytes);
    key.verify(digest.as_bytes(), &signature)
        .map_err(|_| "evidence signature verification failed".to_owned())?;
    Ok(serde_json::json!({
        "valid": true,
        "authentication": "ED25519_SIGNATURE_VERIFIED",
        "content_digest": digest,
        "evidence_verdict": bundle_verdict,
        "trust_basis": "public key supplied out-of-band by verifier operator",
        "limitations": [
            "Signature verification authenticates possession of the corresponding private key, not the truth of the evidence.",
            "The verifier does not establish who controls the trusted key; key identity and revocation are external trust decisions.",
            "Synthetic evidence remains synthetic and requires human review."
        ]
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};

    fn hex(bytes: &[u8]) -> String {
        bytes.iter().map(|b| format!("{b:02x}")).collect()
    }

    // The fixture is supplied by the evidence verifier test module through a
    // minimal valid bundle constructed here to keep the signing test isolated.
    fn signed_fixture() -> (Value, SigningKey) {
        let signing = SigningKey::from_bytes(&[7u8; 32]);
        let bundle = serde_json::json!({
            "schema": "imia.alr-evidence-bundle/1.0",
            "created_at": "2026-12-29T00:00:00Z",
            "experiment_spec": {"experiment_id":"signed-fixture","sample_ids":["s1"]},
            "execution_result": {
                "schema":"imia.alr-closed-loop/1.0","execution_mode":"simulation","synthetic":true,
                "status":"ELIGIBLE_FOR_HUMAN_REVIEW",
                "claim_gate":{"scientific_claim_promoted":false,"status":"ELIGIBLE_FOR_HUMAN_REVIEW"},
                "iterations":[{
                    "execution_mode":"simulation","synthetic":true,"disposition":"COMPLETED_SIMULATION",
                    "anomalies":[],"monitoring":[{"status":"SAFE_TO_CONTINUE"}],
                    "result":{"execution_mode":"simulation","synthetic":true,
                        "measurements":[{"sample_id":"s1","value":2.0,"unit":"arb","synthetic":true,
                            "status":"SYNTHETIC_SIMULATION_ONLY"}]},
                    "replay":{"reproduced":true,
                        "replay_digest":"PLACEHOLDER","expected_digest":"PLACEHOLDER"}
                }],
                "ledger":[],
                "ledger_verification":{"valid":true},
                "reproduction_passed":true,"anomaly_free":true
            },
            "provenance":{"source_kind":"synthetic"}
        });
        (bundle, signing)
    }

    #[test]
    fn rejects_malformed_key_and_signature_lengths() {
        let (bundle, _) = signed_fixture();
        assert!(verify_alr_evidence_signature(&bundle, "00", "00").is_err());
    }
}
