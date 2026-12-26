//! Campaign-specific obligation templates for the six Millennium research tracks.
//!
//! These profiles define what must be specified before a meaningful uniformity
//! audit can be attempted. They deliberately contain no guessed theorem statement
//! and never mark a mathematical claim as proved.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CampaignId {
    RiemannHypothesis,
    NavierStokes,
    YangMillsMassGap,
    HodgeConjecture,
    BirchSwinnertonDyer,
    PVsNP,
}

impl CampaignId {
    pub const ALL: [Self; 6] = [
        Self::RiemannHypothesis,
        Self::NavierStokes,
        Self::YangMillsMassGap,
        Self::HodgeConjecture,
        Self::BirchSwinnertonDyer,
        Self::PVsNP,
    ];

    pub fn as_str(self) -> &'static str {
        match self {
            Self::RiemannHypothesis => "riemann-hypothesis",
            Self::NavierStokes => "navier-stokes",
            Self::YangMillsMassGap => "yang-mills-mass-gap",
            Self::HodgeConjecture => "hodge-conjecture",
            Self::BirchSwinnertonDyer => "birch-swinnerton-dyer",
            Self::PVsNP => "p-vs-np",
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub struct CampaignProfile {
    pub id: CampaignId,
    pub name: &'static str,
    pub specification_fields: &'static [&'static str],
    pub uniformity_questions: &'static [&'static str],
}

pub const PROFILES: [CampaignProfile; 6] = [
    CampaignProfile {
        id: CampaignId::RiemannHypothesis,
        name: "Riemann Hypothesis",
        specification_fields: &[
            "exact official proposition and normalization",
            "domain and quantifiers for the complex variable",
            "definition and scope of nontrivial zeros",
            "all auxiliary hypotheses and equivalent criteria",
        ],
        uniformity_questions: &[
            "Are constants independent of height and zero index?",
            "Does any zero-free or density estimate cover the full required domain?",
            "Is the limiting argument uniform rather than pointwise?",
        ],
    },
    CampaignProfile {
        id: CampaignId::NavierStokes,
        name: "Navier-Stokes existence and smoothness",
        specification_fields: &[
            "spatial domain, dimension, and boundary conditions",
            "forcing class and time interval",
            "initial-data regularity, size, and admissibility",
            "solution concept and exact global regularity conclusion",
        ],
        uniformity_questions: &[
            "Are estimates uniform in Galerkin or frequency truncation?",
            "Are constants controlled independently of approximation dimension?",
            "Does compactness or passage to the limit preserve the required regularity?",
        ],
    },
    CampaignProfile {
        id: CampaignId::YangMillsMassGap,
        name: "Yang-Mills existence and mass gap",
        specification_fields: &[
            "gauge group and spacetime dimension",
            "axioms and continuum theory construction",
            "observable algebra and state space",
            "precise positive spectral-gap statement",
        ],
        uniformity_questions: &[
            "Are estimates uniform as lattice spacing tends to zero?",
            "Is the lower spectral bound independent of volume and regulator?",
            "Are positivity and locality preserved in the continuum limit?",
        ],
    },
    CampaignProfile {
        id: CampaignId::HodgeConjecture,
        name: "Hodge conjecture",
        specification_fields: &[
            "smooth projective variety and base field",
            "cohomological degree and codimension",
            "rational Hodge class and coefficient conventions",
            "exact algebraic-cycle conclusion",
        ],
        uniformity_questions: &[
            "Which steps are uniform across the specified class of varieties?",
            "Are bounds or constructions independent of auxiliary embeddings?",
            "Does any deformation or specialization argument preserve algebraicity?",
        ],
    },
    CampaignProfile {
        id: CampaignId::BirchSwinnertonDyer,
        name: "Birch and Swinnerton-Dyer conjecture",
        specification_fields: &[
            "elliptic curve, base field, and hypotheses",
            "Mordell-Weil rank and Selmer-group conventions",
            "L-function normalization and analytic continuation domain",
            "order-of-vanishing claim and leading-term formula scope",
        ],
        uniformity_questions: &[
            "Are constants uniform across the declared family of curves?",
            "Are bounds independent of auxiliary primes and finite-level choices?",
            "Does the argument control the full rank and leading-term statement?",
        ],
    },
    CampaignProfile {
        id: CampaignId::PVsNP,
        name: "P versus NP",
        specification_fields: &[
            "exact complexity classes and machine or circuit model",
            "input-length and resource quantifiers",
            "reduction type and uniformity convention",
            "precise lower-bound or class-separation proposition",
        ],
        uniformity_questions: &[
            "Are lower bounds uniform over all input lengths?",
            "Are constants and advice bounds independent of length?",
            "Does the argument address the declared model without hidden restrictions?",
        ],
    },
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CampaignObligationDraft {
    pub campaign_id: String,
    pub campaign_name: String,
    pub required_specifications: Vec<String>,
    pub uniformity_questions: Vec<String>,
    pub unresolved_specifications: Vec<String>,
    pub theorem_statement: Option<String>,
}

impl CampaignObligationDraft {
    pub fn specification_complete(&self) -> bool {
        self.unresolved_specifications.is_empty()
            && self
                .theorem_statement
                .as_deref()
                .is_some_and(|s| !s.trim().is_empty())
    }

    /// Comment-only Lean intake: no theorem declaration and no admitted proof.
    pub fn lean_intake_scaffold(&self) -> String {
        let mut lines = vec![
            "-- IMIA UBGE-Ω campaign obligation intake.".to_string(),
            "-- NOT A THEOREM, NOT A PROOF, AND NOT A LEAN VERIFICATION RESULT.".to_string(),
            format!("-- Campaign: {}", self.campaign_id),
            format!("-- Name: {}", self.campaign_name),
            "-- Supply and review the exact proposition before adding Lean declarations."
                .to_string(),
            "-- Required mathematical specifications:".to_string(),
        ];
        for field in &self.required_specifications {
            lines.push(format!("--   [ ] {}", one_line(field)));
        }
        lines.push("-- Uniformity questions to resolve:".to_string());
        for question in &self.uniformity_questions {
            lines.push(format!("--   [ ] {}", one_line(question)));
        }
        lines.push("-- Unresolved specifications:".to_string());
        for field in &self.unresolved_specifications {
            lines.push(format!("--   [ ] {}", one_line(field)));
        }
        lines.join("\n") + "\n"
    }
}

fn one_line(value: &str) -> String {
    value.replace('\r', " ").replace('\n', " ")
}

pub fn campaign_profiles() -> &'static [CampaignProfile; 6] {
    &PROFILES
}

pub fn obligation_draft(id: CampaignId) -> CampaignObligationDraft {
    let profile = PROFILES
        .iter()
        .find(|p| p.id == id)
        .expect("all campaign IDs have profiles");
    CampaignObligationDraft {
        campaign_id: profile.id.as_str().to_string(),
        campaign_name: profile.name.to_string(),
        required_specifications: profile
            .specification_fields
            .iter()
            .map(|s| (*s).to_string())
            .collect(),
        uniformity_questions: profile
            .uniformity_questions
            .iter()
            .map(|s| (*s).to_string())
            .collect(),
        unresolved_specifications: profile
            .specification_fields
            .iter()
            .map(|s| (*s).to_string())
            .collect(),
        theorem_statement: None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_six_registry_campaign_ids_have_profiles() {
        let ids: Vec<_> = campaign_profiles().iter().map(|p| p.id.as_str()).collect();
        assert_eq!(
            ids,
            vec![
                "riemann-hypothesis",
                "navier-stokes",
                "yang-mills-mass-gap",
                "hodge-conjecture",
                "birch-swinnerton-dyer",
                "p-vs-np"
            ]
        );
    }

    #[test]
    fn every_draft_starts_blocked_until_reviewed_specification_is_supplied() {
        for id in CampaignId::ALL {
            let draft = obligation_draft(id);
            assert!(!draft.specification_complete());
            assert_eq!(
                draft.required_specifications,
                draft.unresolved_specifications
            );
            assert!(draft.theorem_statement.is_none());
        }
    }

    #[test]
    fn lean_intake_is_comment_only_and_contains_no_fake_proof() {
        let source = obligation_draft(CampaignId::NavierStokes).lean_intake_scaffold();
        assert!(source.lines().all(|line| line.starts_with("--")));
        assert!(!source.contains("sorry"));
        assert!(source.contains("uniform in Galerkin or frequency truncation"));
        assert!(source.contains("NOT A THEOREM"));
    }

    #[test]
    fn supplied_statement_does_not_hide_missing_specifications() {
        let mut draft = obligation_draft(CampaignId::PVsNP);
        draft.theorem_statement = Some("P != NP".into());
        assert!(!draft.specification_complete());
        draft.unresolved_specifications.clear();
        assert!(draft.specification_complete());
    }
}
