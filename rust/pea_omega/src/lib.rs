//! Typed PEA-Ω measurement contract and fail-closed governance invariants.
//! Independent Rust reference estimators are exposed in independent_validation;
//! the Python adapter remains the current end-user measurement interface.

pub mod independent_validation;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MeasurementStatus { GapsIdentified, NoDeclaredGaps, NotAssessed, NotProvided }

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DimensionMeasurement {
    pub dimension: String,
    pub status: MeasurementStatus,
    pub observed_gap_items: Option<u64>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MeasurementContract {
    pub schema: String,
    pub measurement_id: String,
    pub tga_report_digest: String,
    pub dimensions: Vec<DimensionMeasurement>,
    pub claim_promotion_authorized: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ContractError {
    InvalidSchema, EmptyMeasurementId, InvalidDigest, DuplicateDimension,
    InconsistentDimensionStatus, ClaimPromotionMustRemainDisabled,
}

impl MeasurementContract {
    pub fn validate(&self) -> Result<(), ContractError> {
        if self.schema != "imia.pea.measurement.v1" { return Err(ContractError::InvalidSchema); }
        if self.measurement_id.trim().is_empty() { return Err(ContractError::EmptyMeasurementId); }
        if self.tga_report_digest.len() != 64
            || !self.tga_report_digest.chars().all(|c| c.is_ascii_hexdigit()) {
            return Err(ContractError::InvalidDigest);
        }
        if self.claim_promotion_authorized {
            return Err(ContractError::ClaimPromotionMustRemainDisabled);
        }
        let mut seen = std::collections::BTreeSet::new();
        for item in &self.dimensions {
            if !seen.insert(item.dimension.as_str()) { return Err(ContractError::DuplicateDimension); }
            if !["structural", "connectivity", "constraint", "evidence",
                 "descriptive_invariant", "dynamic", "causal"].contains(&item.dimension.as_str()) {
                return Err(ContractError::InconsistentDimensionStatus);
            }
            match item.status {
                MeasurementStatus::NotAssessed | MeasurementStatus::NotProvided
                    if item.observed_gap_items.is_some() =>
                    return Err(ContractError::InconsistentDimensionStatus),
                MeasurementStatus::GapsIdentified | MeasurementStatus::NoDeclaredGaps
                    if item.observed_gap_items.is_none() =>
                    return Err(ContractError::InconsistentDimensionStatus),
                MeasurementStatus::GapsIdentified if item.observed_gap_items == Some(0) =>
                    return Err(ContractError::InconsistentDimensionStatus),
                MeasurementStatus::NoDeclaredGaps if item.observed_gap_items != Some(0) =>
                    return Err(ContractError::InconsistentDimensionStatus),
                _ => {}
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn contract() -> MeasurementContract {
        MeasurementContract {
            schema: "imia.pea.measurement.v1".into(),
            measurement_id: "measurement-001".into(),
            tga_report_digest: "a".repeat(64),
            dimensions: vec![
                DimensionMeasurement { dimension: "structural".into(),
                    status: MeasurementStatus::GapsIdentified, observed_gap_items: Some(2) },
                DimensionMeasurement { dimension: "causal".into(),
                    status: MeasurementStatus::NotAssessed, observed_gap_items: None },
            ],
            claim_promotion_authorized: false,
        }
    }
    #[test] fn accepts_valid_advisory_contract() { assert_eq!(contract().validate(), Ok(())); }
    #[test] fn rejects_claim_promotion() {
        let mut value = contract(); value.claim_promotion_authorized = true;
        assert_eq!(value.validate(), Err(ContractError::ClaimPromotionMustRemainDisabled));
    }
    #[test] fn rejects_malformed_digest() {
        let mut value = contract(); value.tga_report_digest = "bad".into();
        assert_eq!(value.validate(), Err(ContractError::InvalidDigest));
    }
    #[test] fn rejects_duplicate_dimensions() {
        let mut value = contract(); value.dimensions.push(value.dimensions[0].clone());
        assert_eq!(value.validate(), Err(ContractError::DuplicateDimension));
    }
    #[test] fn rejects_numeric_value_for_unassessed_dimension() {
        let mut value = contract(); value.dimensions[1].observed_gap_items = Some(0);
        assert_eq!(value.validate(), Err(ContractError::InconsistentDimensionStatus));
    }
}
