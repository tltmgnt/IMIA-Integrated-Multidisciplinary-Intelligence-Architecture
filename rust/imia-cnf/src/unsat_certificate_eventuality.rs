//! E053-E065 evidence-bound UNSAT certificate eventuality classification.
//!
//! Uses the existing bounded text-DRAT checker and conservative adjudication.
//! A successful local checker result is not independent reproduction or a
//! general proof of solver correctness.

use crate::drat::verify_drat_adjudicated;
use crate::drat_adjudication::ProofOutcome;
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

pub const SOURCE_COMPONENT: &str = "rust/imia-cnf/src/unsat_certificate_eventuality.rs";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct UnsatCertificateObservation {
    pub occurrence_id: String,
    pub source_commit: String,
    pub checker_identity: String,
    pub checker_version: String,
    pub independent_checker_identity: Option<String>,
    pub dimacs: Vec<u8>,
    pub certificate: Option<Vec<u8>>,
    pub expected_formula_sha256: String,
    pub evidence_refs: Vec<String>,
    /// Supervisor-captured checker crash, not inferred from an error result.
    pub checker_crashed: bool,
    /// Actual independent checker result differs from this checker's result.
    pub checker_version_disagreement: bool,
    /// A configured secondary checker was unavailable.
    pub independent_checker_unavailable: bool,
    /// Independent reproduction was attempted and failed.
    pub independent_reproduction_failed: bool,
    /// The certificate format was identified but is not supported here.
    pub unsupported_certificate_format: bool,
    /// Explicit upstream provenance check found missing provenance.
    pub provenance_missing: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct UnsatCertificateEventCandidate {
    pub event_id: &'static str,
    pub occurrence_id: String,
    pub source_commit: String,
    pub source_component: &'static str,
    pub reason: &'static str,
    pub formula_sha256: String,
    pub certificate_sha256: Option<String>,
    pub evidence_refs: Vec<String>,
    pub verification_status: &'static str,
    pub governance_decision: &'static str,
}

fn valid_hex(value: &str, length: usize) -> bool {
    value.len() == length && value.bytes().all(|b| b.is_ascii_hexdigit())
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn validate(o: &UnsatCertificateObservation) -> Result<(), String> {
    if o.occurrence_id.trim().is_empty() {
        return Err("occurrence_id is required".into());
    }
    if !valid_hex(&o.source_commit, 40) {
        return Err("source_commit must be a full hexadecimal commit SHA".into());
    }
    if o.checker_identity.trim().is_empty() || o.checker_version.trim().is_empty() {
        return Err("checker identity and version are required".into());
    }
    if !valid_hex(&o.expected_formula_sha256, 64) {
        return Err("expected formula digest must be a SHA-256 hex value".into());
    }
    if o.evidence_refs.is_empty() {
        return Err("content-addressed evidence references are required".into());
    }
    let mut unique = BTreeSet::new();
    for reference in &o.evidence_refs {
        let hash = reference
            .strip_prefix("artifact:sha256:")
            .or_else(|| reference.strip_prefix("sha256:"))
            .ok_or_else(|| "evidence references must be SHA-256 content addresses".to_owned())?;
        if !valid_hex(hash, 64) || hash.bytes().any(|b| b.is_ascii_uppercase()) {
            return Err("evidence references must use lowercase SHA-256 digests".into());
        }
        if !unique.insert(reference) {
            return Err("duplicate evidence reference".into());
        }
    }
    Ok(())
}

/// Classify only evidence actually present in the observation. Missing proof,
/// malformed proof, failed derivation, and incomplete refutation are kept
/// distinct. Candidate records never self-promote to accepted evidence.
pub fn classify_unsat_certificate_eventualities(
    o: &UnsatCertificateObservation,
) -> Result<Vec<UnsatCertificateEventCandidate>, String> {
    validate(o)?;
    let formula_hash = digest(&o.dimacs);
    let certificate_hash = o.certificate.as_ref().map(|bytes| digest(bytes));
    let mut events = Vec::new();
    let mut emit = |event_id, reason| {
        events.push(UnsatCertificateEventCandidate {
            event_id,
            occurrence_id: format!("{}:{event_id}", o.occurrence_id),
            source_commit: o.source_commit.clone(),
            source_component: SOURCE_COMPONENT,
            reason,
            formula_sha256: formula_hash.clone(),
            certificate_sha256: certificate_hash.clone(),
            evidence_refs: o.evidence_refs.clone(),
            verification_status: "UNVERIFIED",
            governance_decision: "PENDING",
        });
    };

    if match o.certificate.as_ref() {
        None => true,
        Some(bytes) => bytes.is_empty(),
    } {
        emit("E054", "UNSAT certificate bytes are absent or empty.");
    } else if o.unsupported_certificate_format {
        emit(
            "E062",
            "Certificate format is explicitly identified as unsupported by this checker.",
        );
    } else if formula_hash != o.expected_formula_sha256 {
        emit(
            "E059",
            "Exact DIMACS bytes do not match the expected formula digest.",
        );
    } else {
        let proof = o
            .certificate
            .as_ref()
            .expect("missing certificate handled above");
        match verify_drat_adjudicated(&o.dimacs, proof, Some(&o.expected_formula_sha256)) {
            Ok(report) => match report.adjudication.outcome {
                ProofOutcome::ValidCompleteRefutation => {
                    emit("E053", "Bounded text-DRAT checker accepted a complete refutation with no unexamined suffix.");
                }
                ProofOutcome::ValidDerivationPrefix | ProofOutcome::Inconclusive => {
                    emit(
                        "E058",
                        "Certificate did not establish a complete adjudicated refutation.",
                    );
                }
                ProofOutcome::InvalidSyntax => {
                    emit(
                        "E055",
                        "Certificate failed the bounded text-DRAT syntax grammar.",
                    );
                }
                ProofOutcome::InvalidDerivation => {
                    emit(
                        "E057",
                        "Certificate contains an invalid DRAT derivation step.",
                    );
                }
                ProofOutcome::UnsupportedProfileFeature => {
                    emit(
                        "E062",
                        "Certificate requires an unsupported DRAT profile feature.",
                    );
                }
            },
            Err(error) => {
                let message = error.0.to_ascii_lowercase();
                if message.contains("outside dimacs variable range")
                    || message.contains("variable range")
                {
                    emit(
                        "E056",
                        "Certificate references a variable or clause literal outside the formula range.",
                    );
                } else if message.contains("not utf-8")
                    || message.contains("malformed")
                    || message.contains("missing zero")
                    || message.contains("tautological")
                    || message.contains("duplicate literal")
                    || message.contains("no terminating zero")
                {
                    emit(
                        "E055",
                        "Certificate is malformed under the supported bounded text-DRAT grammar.",
                    );
                } else if message.contains("incomplete drat proof")
                    || message.contains("final empty clause not derived")
                {
                    emit(
                        "E058",
                        "Certificate contains a valid or parseable derivation prefix but no terminal empty clause.",
                    );
                } else {
                    emit(
                        "E057",
                        "Certificate checker rejected a derivation or source-bound verification step.",
                    );
                }
            }
        }
    }

    if o.checker_crashed {
        emit(
            "E060",
            "Supervisor evidence records a certificate-checker crash.",
        );
    }
    if o.checker_version_disagreement {
        emit(
            "E061",
            "Actual checker-version comparison produced conflicting outcomes.",
        );
    }
    if o.independent_checker_unavailable || o.independent_checker_identity.is_none() {
        emit(
            "E063",
            "No available independent checker identity is bound to this observation.",
        );
    }
    if o.provenance_missing {
        emit(
            "E064",
            "Upstream provenance validation explicitly reported missing provenance.",
        );
    }
    if o.independent_reproduction_failed {
        emit("E065", "An attempted independent reproduction failed.");
    }

    Ok(events)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn observation() -> UnsatCertificateObservation {
        let dimacs = b"p cnf 1 2\n1 0\n-1 0\n".to_vec();
        UnsatCertificateObservation {
            expected_formula_sha256: digest(&dimacs),
            occurrence_id: "unsat-run-1".into(),
            source_commit: "a".repeat(40),
            checker_identity: "imia-drat-checker".into(),
            checker_version: "1.0.0".into(),
            independent_checker_identity: Some("drat-trim@pinned".into()),
            dimacs,
            certificate: Some(b"0\n".to_vec()),
            evidence_refs: vec![format!("artifact:sha256:{}", "c".repeat(64))],
            checker_crashed: false,
            checker_version_disagreement: false,
            independent_checker_unavailable: false,
            independent_reproduction_failed: false,
            unsupported_certificate_format: false,
            provenance_missing: false,
        }
    }

    fn ids(o: &UnsatCertificateObservation) -> Vec<&'static str> {
        classify_unsat_certificate_eventualities(o)
            .unwrap()
            .into_iter()
            .map(|e| e.event_id)
            .collect()
    }

    #[test]
    fn accepts_complete_bounded_drat_certificate_as_unverified_candidate() {
        assert_eq!(ids(&observation()), vec!["E053"]);
        let events = classify_unsat_certificate_eventualities(&observation()).unwrap();
        assert_eq!(events[0].verification_status, "UNVERIFIED");
        assert_eq!(events[0].governance_decision, "PENDING");
    }

    #[test]
    fn distinguishes_missing_malformed_invalid_and_incomplete_certificates() {
        let mut o = observation();
        o.certificate = None;
        assert_eq!(ids(&o), vec!["E054"]);
        let mut o = observation();
        o.certificate = Some(b"not-a-record".to_vec());
        assert_eq!(ids(&o), vec!["E055"]);
        let mut o = observation();
        o.dimacs = b"p cnf 3 2\n1 2 0\n-2 3 0\n".to_vec();
        o.expected_formula_sha256 = digest(&o.dimacs);
        o.certificate = Some(b"2 0\n0\n".to_vec());
        assert_eq!(ids(&o), vec!["E057"]);
        let mut o = observation();
        o.dimacs = b"p cnf 2 2\n1 0\n-1 2 0\n".to_vec();
        o.expected_formula_sha256 = digest(&o.dimacs);
        o.certificate = Some(b"2 0\n".to_vec());
        assert_eq!(ids(&o), vec!["E058"]);
    }

    #[test]
    fn detects_formula_substitution_and_out_of_range_reference() {
        let mut o = observation();
        o.expected_formula_sha256 = "d".repeat(64);
        assert_eq!(ids(&o), vec!["E059"]);
        let mut o = observation();
        o.certificate = Some(b"2 0\n0\n".to_vec());
        assert_eq!(ids(&o), vec!["E056"]);
    }

    #[test]
    fn preserves_explicit_checker_and_provenance_observations() {
        let mut o = observation();
        o.checker_crashed = true;
        o.checker_version_disagreement = true;
        o.independent_checker_unavailable = true;
        o.independent_checker_identity = None;
        o.provenance_missing = true;
        o.independent_reproduction_failed = true;
        o.unsupported_certificate_format = true;
        let found = ids(&o);
        for expected in ["E060", "E061", "E062", "E063", "E064", "E065"] {
            assert!(found.contains(&expected), "missing {expected}: {found:?}");
        }
    }

    #[test]
    fn rejects_missing_provenance_and_malformed_identity() {
        let mut o = observation();
        o.evidence_refs.clear();
        assert!(classify_unsat_certificate_eventualities(&o).is_err());
        let mut o = observation();
        o.source_commit = "short".into();
        assert!(classify_unsat_certificate_eventualities(&o).is_err());
    }
}
