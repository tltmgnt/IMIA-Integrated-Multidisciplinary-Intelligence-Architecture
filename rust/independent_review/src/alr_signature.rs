//! Detached Ed25519 authentication for ALR evidence bundles.
//! The trusted public key must be supplied out-of-band by the verifier operator.
use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::Value;
use crate::alr_evidence::{evidence_content_digest, verify_alr_evidence_bundle};

fn decode_hex<const N: usize>(value: &str, label: &str) -> Result<[u8; N], String> {
    let bytes = value.as_bytes();
    if bytes.len() != N * 2 {
        return Err(format!("{label} must contain exactly {} ASCII hex characters", N * 2));
    }

    fn nibble(byte: u8) -> Option<u8> {
        match byte {
            b'0'..=b'9' => Some(byte - b'0'),
            b'a'..=b'f' => Some(byte - b'a' + 10),
            b'A'..=b'F' => Some(byte - b'A' + 10),
            _ => None,
        }
    }

    let mut out = [0u8; N];
    for (index, pair) in bytes.as_chunks::<2>().0.iter().enumerate() {
        let high = nibble(pair[0]).ok_or_else(|| format!("{label} contains invalid hexadecimal"))?;
        let low = nibble(pair[1]).ok_or_else(|| format!("{label} contains invalid hexadecimal"))?;
        out[index] = (high << 4) | low;
    }
    Ok(out)
}

/// Authenticate the canonical evidence digest with an externally trusted key.
pub fn verify_alr_evidence_signature(
    bundle: &Value,
    public_key_hex: &str,
    signature_hex: &str,
) -> Result<Value, String> {
    let key_bytes = decode_hex::<32>(public_key_hex, "public key")?;
    let signature_bytes = decode_hex::<64>(signature_hex, "signature")?;
    let key = VerifyingKey::from_bytes(&key_bytes)
        .map_err(|e| format!("invalid Ed25519 public key: {e}"))?;
    let signature = Signature::from_bytes(&signature_bytes);
    let digest = evidence_content_digest(bundle)?;
    key.verify_strict(digest.as_bytes(), &signature)
        .map_err(|_| "evidence signature verification failed".to_owned())?;
    let evidence_verdict = verify_alr_evidence_bundle(bundle)?;
    Ok(serde_json::json!({
        "valid": true,
        "authentication": "ED25519_SIGNATURE_VERIFIED",
        "content_digest": digest,
        "evidence_verdict": evidence_verdict,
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
    use serde_json::json;
    use sha2::{Digest, Sha256};

    fn digest(value: &Value) -> String {
        format!("{:x}", Sha256::digest(serde_json::to_vec(value).unwrap()))
    }
    fn hex(bytes: &[u8]) -> String {
        bytes.iter().map(|b| format!("{b:02x}")).collect()
    }
    fn event(sequence: u64, from: &str, to: &str, previous: &str) -> Value {
        let mut value = json!({"sequence":sequence,"from":from,"to":to,
            "previous_digest":previous,"reason":"signature fixture"});
        value["event_digest"] = Value::String(digest(&value));
        value
    }
    fn signed_fixture() -> (Value, SigningKey) {
        let e1 = event(1, "CREATED", "PREFLIGHT", "GENESIS");
        let e2 = event(2, "PREFLIGHT", "READY", e1["event_digest"].as_str().unwrap());
        let e3 = event(3, "READY", "RUNNING", e2["event_digest"].as_str().unwrap());
        let e4 = event(4, "RUNNING", "COMPLETED", e3["event_digest"].as_str().unwrap());
        let raw = json!({"execution_mode":"simulation","synthetic":true,
            "measurements":[{"sample_id":"s1","value":2.0,"unit":"arb","synthetic":true,
                "status":"SYNTHETIC_SIMULATION_ONLY"}]});
        let raw_digest = digest(&raw);
        let iteration = json!({"execution_mode":"simulation","synthetic":true,
            "disposition":"COMPLETED_SIMULATION","anomalies":[],
            "monitoring":[{"status":"SAFE_TO_CONTINUE"}],"result":raw,
            "replay":{"reproduced":true,"replay_digest":raw_digest,"expected_digest":raw_digest}});
        let mut bundle = json!({"schema":"imia.alr-evidence-bundle/1.0",
            "created_at":"2026-12-29T00:00:00Z",
            "experiment_spec":{"experiment_id":"signed-fixture","sample_ids":["s1"]},
            "execution_result":{"schema":"imia.alr-closed-loop/1.0",
                "execution_mode":"simulation","synthetic":true,
                "status":"ELIGIBLE_FOR_HUMAN_REVIEW",
                "claim_gate":{"scientific_claim_promoted":false,"status":"ELIGIBLE_FOR_HUMAN_REVIEW"},
                "iterations":[iteration],"ledger":[e1,e2,e3,e4],
                "ledger_verification":{"valid":true},"reproduction_passed":true,"anomaly_free":true},
            "provenance":{"source_kind":"synthetic"}});
        bundle["content_digest"] = Value::String(evidence_content_digest(&bundle).unwrap());
        (bundle, SigningKey::from_bytes(&[7u8; 32]))
    }

    #[test]
    fn verifies_valid_signature_and_rejects_tampering() {
        let (bundle, signing) = signed_fixture();
        let digest = evidence_content_digest(&bundle).unwrap();
        let signature = signing.sign(digest.as_bytes());
        let key_hex = hex(signing.verifying_key().as_bytes());
        let signature_hex = hex(&signature.to_bytes());
        assert!(verify_alr_evidence_signature(&bundle, &key_hex, &signature_hex).is_ok());

        let mut changed = bundle.clone();
        changed["provenance"]["source_kind"] = Value::String("altered".into());
        assert!(verify_alr_evidence_signature(&changed, &key_hex, &signature_hex).is_err());
    }

    #[test]
    fn rejects_malformed_key_and_signature_lengths() {
        let (bundle, _) = signed_fixture();
        assert!(verify_alr_evidence_signature(&bundle, "00", "00").is_err());
    }

    #[test]
    fn rejects_non_ascii_hex_without_panicking() {
        let input = format!("{}a", "€".repeat(21));
        assert_eq!(input.len(), 64);
        assert!(decode_hex::<32>(&input, "public key").is_err());
    }

    #[test]
    fn rejects_invalid_hex_digits_without_panicking() {
        let input = format!("{}g", "0".repeat(63));
        assert!(decode_hex::<32>(&input, "public key").is_err());
    }

    #[test]
    fn rejects_wrong_key_and_modified_signature() {
        let (bundle, signing) = signed_fixture();
        let digest = evidence_content_digest(&bundle).unwrap();
        let signature = signing.sign(digest.as_bytes());
        let signature_hex = hex(&signature.to_bytes());
        let wrong_key = SigningKey::from_bytes(&[8u8; 32]);
        let wrong_key_hex = hex(wrong_key.verifying_key().as_bytes());
        let correct_key_hex = hex(signing.verifying_key().as_bytes());

        assert!(verify_alr_evidence_signature(&bundle, &wrong_key_hex, &signature_hex).is_err());
        let mut altered = signature.to_bytes();
        altered[0] ^= 1;
        assert!(verify_alr_evidence_signature(&bundle, &correct_key_hex, &hex(&altered)).is_err());
    }

    #[test]
    fn rejects_signed_bundle_that_fails_semantic_validation() {
        let (mut bundle, signing) = signed_fixture();
        bundle["execution_result"]["execution_mode"] = serde_json::json!("physical");
        let digest = evidence_content_digest(&bundle).unwrap();
        bundle["content_digest"] = Value::String(digest.clone());
        let signature = signing.sign(digest.as_bytes());

        let result = verify_alr_evidence_signature(
            &bundle,
            &hex(signing.verifying_key().as_bytes()),
            &hex(&signature.to_bytes()),
        );
        assert!(result.is_err());
    }

    #[test]
    fn rejects_weak_ed25519_public_key() {
        let (bundle, _) = signed_fixture();
        let mut weak_key = [0u8; 32];
        weak_key[0] = 1; // compressed Edwards identity (small-order point)
        assert!(verify_alr_evidence_signature(&bundle, &hex(&weak_key), &"00".repeat(64)).is_err());
    }
}
