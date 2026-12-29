//! Explicit semantic crosswalk between UEE v1 and IMIA's six coverage dimensions.
//!
//! The models are not isomorphic: UEE has Verification but no Recovery;
//! IMIA has Recovery but treats verification as an evidence gate. This module
//! prevents adapters from silently renaming either concept or inferring PASS.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum UeeDimension { Detection, Classification, Handling, Persistence, Governance, Verification }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ImiaCoverageDimension { Detection, Classification, Handling, EvidencePersistence, Recovery, Governance }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum UeeToImiaAlignment { Direct(ImiaCoverageDimension), VerificationGateOnly }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ImiaToUeeAlignment { Direct(UeeDimension), HostSpecificNoUeeEquivalent }

pub fn uee_to_imia(dimension: UeeDimension) -> UeeToImiaAlignment {
    match dimension {
        UeeDimension::Detection => UeeToImiaAlignment::Direct(ImiaCoverageDimension::Detection),
        UeeDimension::Classification => UeeToImiaAlignment::Direct(ImiaCoverageDimension::Classification),
        UeeDimension::Handling => UeeToImiaAlignment::Direct(ImiaCoverageDimension::Handling),
        UeeDimension::Persistence => UeeToImiaAlignment::Direct(ImiaCoverageDimension::EvidencePersistence),
        UeeDimension::Governance => UeeToImiaAlignment::Direct(ImiaCoverageDimension::Governance),
        UeeDimension::Verification => UeeToImiaAlignment::VerificationGateOnly,
    }
}

pub fn imia_to_uee(dimension: ImiaCoverageDimension) -> ImiaToUeeAlignment {
    match dimension {
        ImiaCoverageDimension::Detection => ImiaToUeeAlignment::Direct(UeeDimension::Detection),
        ImiaCoverageDimension::Classification => ImiaToUeeAlignment::Direct(UeeDimension::Classification),
        ImiaCoverageDimension::Handling => ImiaToUeeAlignment::Direct(UeeDimension::Handling),
        ImiaCoverageDimension::EvidencePersistence => ImiaToUeeAlignment::Direct(UeeDimension::Persistence),
        ImiaCoverageDimension::Governance => ImiaToUeeAlignment::Direct(UeeDimension::Governance),
        ImiaCoverageDimension::Recovery => ImiaToUeeAlignment::HostSpecificNoUeeEquivalent,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn five_dimensions_have_semantic_direct_mappings() {
        let pairs = [
            (UeeDimension::Detection, ImiaCoverageDimension::Detection),
            (UeeDimension::Classification, ImiaCoverageDimension::Classification),
            (UeeDimension::Handling, ImiaCoverageDimension::Handling),
            (UeeDimension::Persistence, ImiaCoverageDimension::EvidencePersistence),
            (UeeDimension::Governance, ImiaCoverageDimension::Governance),
        ];
        for (uee, imia) in pairs {
            assert_eq!(uee_to_imia(uee), UeeToImiaAlignment::Direct(imia));
            assert_eq!(imia_to_uee(imia), ImiaToUeeAlignment::Direct(uee));
        }
    }
    #[test]
    fn uee_verification_is_a_gate_not_an_imia_coverage_dimension() {
        assert_eq!(uee_to_imia(UeeDimension::Verification), UeeToImiaAlignment::VerificationGateOnly);
    }
    #[test]
    fn imia_recovery_remains_a_host_specific_dimension() {
        assert_eq!(imia_to_uee(ImiaCoverageDimension::Recovery), ImiaToUeeAlignment::HostSpecificNoUeeEquivalent);
    }
    #[test]
    fn all_six_dimensions_are_accounted_for_without_aliasing() {
        let uee = [UeeDimension::Detection, UeeDimension::Classification, UeeDimension::Handling,
            UeeDimension::Persistence, UeeDimension::Governance, UeeDimension::Verification];
        let imia = [ImiaCoverageDimension::Detection, ImiaCoverageDimension::Classification,
            ImiaCoverageDimension::Handling, ImiaCoverageDimension::EvidencePersistence,
            ImiaCoverageDimension::Recovery, ImiaCoverageDimension::Governance];
        assert_eq!(uee.len(), 6);
        assert_eq!(imia.len(), 6);
        assert_eq!(uee.iter().filter(|d| matches!(uee_to_imia(**d), UeeToImiaAlignment::Direct(_))).count(), 5);
        assert_eq!(imia.iter().filter(|d| matches!(imia_to_uee(**d), ImiaToUeeAlignment::Direct(_))).count(), 5);
    }
}
