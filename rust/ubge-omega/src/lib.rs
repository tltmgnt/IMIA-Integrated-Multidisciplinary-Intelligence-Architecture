//! UBGE-Ω: auditable uniformity and generalization obligations.\n\npub mod campaigns;
//!
//! This crate records whether a proposed estimate is independent of a finite
//! cutoff. It does not prove estimates or authenticate references. A candidate
//! status means only that the metadata is ready for human mathematical review;
//! it never accepts a proof or authorizes claim promotion.

use std::collections::BTreeSet;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BoundDependence {
    IndependentOfCutoff,
    DependsOnCutoff(String),
    Unknown,
}

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub enum Route {
    Exact,
    Analytic,
    Structural,
    Conditional,
    Probabilistic,
    Computational,
    Numerical,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuditStatus {
    BlockedMissingStatement,
    BlockedMissingDomain,
    BlockedMissingQuantifiers,
    BlockedMissingUniformityObligation,
    BlockedCutoffDependence,
    BlockedMissingProofReference,
    CandidateForHumanReview,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CutoffObservation {
    pub cutoff_name: String,
    pub cutoff_value: u64,
    pub observed_value: String,
    pub source_reference: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UniformityObligation {
    pub parameter: String,
    pub required_property: String,
    pub dependence: BoundDependence,
    /// Provenance only; this reference is not fetched or proof-checked.
    pub proof_reference: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LemmaCandidate {
    pub id: String,
    pub statement: String,
    pub quantified_domain: String,
    pub quantifiers: Vec<String>,
    pub assumptions: Vec<String>,
    pub routes: Vec<Route>,
    pub cutoff_observations: Vec<CutoffObservation>,
    pub uniformity: Vec<UniformityObligation>,
    pub falsification_tests: Vec<String>,
    pub known_counterexamples: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AuditReport {
    pub candidate_id: String,
    pub status: AuditStatus,
    pub reasons: Vec<String>,
    pub observed_cutoff_count: usize,
    pub routes_preserved: Vec<Route>,
    pub proof_accepted: bool,
    pub claim_promotion_authorized: bool,
}

impl LemmaCandidate {
    pub fn audit(&self) -> AuditReport {
        let mut reasons = Vec::new();
        let status = if self.statement.trim().is_empty() {
            reasons.push("The candidate theorem statement is empty.".into());
            AuditStatus::BlockedMissingStatement
        } else if self.quantified_domain.trim().is_empty() {
            reasons.push("The quantified domain is not stated.".into());
            AuditStatus::BlockedMissingDomain
        } else if self.quantifiers.is_empty()
            || self.quantifiers.iter().any(|q| q.trim().is_empty())
        {
            reasons.push("Explicit, non-empty quantifiers are required.".into());
            AuditStatus::BlockedMissingQuantifiers
        } else if self.uniformity.is_empty() {
            reasons.push(
                "No uniformity obligation was supplied; absence is not evidence of uniformity."
                    .into(),
            );
            AuditStatus::BlockedMissingUniformityObligation
        } else if self
            .uniformity
            .iter()
            .any(|u| matches!(&u.dependence, BoundDependence::DependsOnCutoff(_)))
        {
            reasons.push("At least one required estimate depends on a finite cutoff.".into());
            AuditStatus::BlockedCutoffDependence
        } else if self.uniformity.iter().any(|u| {
            u.parameter.trim().is_empty()
                || u.required_property.trim().is_empty()
                || matches!(&u.dependence, BoundDependence::Unknown)
                || u.proof_reference
                    .as_deref()
                    .is_none_or(|reference| reference.trim().is_empty())
        }) {
            reasons.push(
                "A uniformity obligation is incomplete, unknown, or lacks a provenance reference."
                    .into(),
            );
            AuditStatus::BlockedMissingProofReference
        } else {
            reasons.push(
                "Metadata is ready for human review only; no proof or reference is checked here."
                    .into(),
            );
            AuditStatus::CandidateForHumanReview
        };

        let routes = self
            .routes
            .iter()
            .cloned()
            .collect::<BTreeSet<_>>()
            .into_iter()
            .collect();
        AuditReport {
            candidate_id: self.id.clone(),
            status,
            reasons,
            observed_cutoff_count: self.cutoff_observations.len(),
            routes_preserved: routes,
            proof_accepted: false,
            claim_promotion_authorized: false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn candidate() -> LemmaCandidate {
        LemmaCandidate {
            id: "lemma-001".into(),
            statement: "For every n in the declared domain, P(n) holds.".into(),
            quantified_domain: "n in N".into(),
            quantifiers: vec!["for all n >= 1".into()],
            assumptions: vec!["A1".into()],
            routes: vec![Route::Analytic, Route::Exact, Route::Analytic],
            cutoff_observations: vec![CutoffObservation {
                cutoff_name: "N".into(),
                cutoff_value: 100,
                observed_value: "0.01".into(),
                source_reference: "experiment:1".into(),
            }],
            uniformity: vec![UniformityObligation {
                parameter: "N".into(),
                required_property: "constant independent of N".into(),
                dependence: BoundDependence::IndependentOfCutoff,
                proof_reference: Some("derivation:draft-7".into()),
            }],
            falsification_tests: vec!["search for a counterexample".into()],
            known_counterexamples: vec![],
        }
    }

    #[test]
    fn finite_observations_do_not_promote_claim() {
        let report = candidate().audit();
        assert_eq!(report.status, AuditStatus::CandidateForHumanReview);
        assert_eq!(report.observed_cutoff_count, 1);
        assert!(!report.proof_accepted);
        assert!(!report.claim_promotion_authorized);
    }

    #[test]
    fn cutoff_dependent_bound_is_blocked() {
        let mut c = candidate();
        c.uniformity[0].dependence = BoundDependence::DependsOnCutoff("log(N)".into());
        assert_eq!(c.audit().status, AuditStatus::BlockedCutoffDependence);
    }

    #[test]
    fn missing_domain_is_blocked() {
        let mut c = candidate();
        c.quantified_domain.clear();
        assert_eq!(c.audit().status, AuditStatus::BlockedMissingDomain);
    }

    #[test]
    fn unknown_uniformity_is_blocked() {
        let mut c = candidate();
        c.uniformity[0].dependence = BoundDependence::Unknown;
        assert_eq!(c.audit().status, AuditStatus::BlockedMissingProofReference);
    }

    #[test]
    fn empty_uniformity_list_is_blocked() {
        let mut c = candidate();
        c.uniformity.clear();
        assert_eq!(
            c.audit().status,
            AuditStatus::BlockedMissingUniformityObligation
        );
    }

    #[test]
    fn empty_statement_is_blocked() {
        let mut c = candidate();
        c.statement.clear();
        assert_eq!(c.audit().status, AuditStatus::BlockedMissingStatement);
    }

    #[test]
    fn blank_quantifier_is_blocked() {
        let mut c = candidate();
        c.quantifiers = vec!["  ".into()];
        assert_eq!(c.audit().status, AuditStatus::BlockedMissingQuantifiers);
    }

    #[test]
    fn blank_proof_reference_is_blocked() {
        let mut c = candidate();
        c.uniformity[0].proof_reference = Some("  ".into());
        assert_eq!(c.audit().status, AuditStatus::BlockedMissingProofReference);
    }

    #[test]
    fn competing_routes_are_preserved_and_deduplicated() {
        let report = candidate().audit();
        assert_eq!(report.routes_preserved, vec![Route::Exact, Route::Analytic]);
    }
}
