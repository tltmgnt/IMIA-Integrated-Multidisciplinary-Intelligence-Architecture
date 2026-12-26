//! Independent std-only statistical reference calculations for PEA-Ω.
 //! These routines are a known-truth oracle, not evidence of psychometric validity.
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

const WILSON_Z_95: f64 = 1.959_963_984_540_054;

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CalibrationCase { pub probability: f64, pub outcome: bool }

#[derive(Debug, Clone, PartialEq)]
pub struct CalibrationBin {
    pub index: usize, pub count: usize, pub mean_probability: f64,
    pub observed_rate: f64, pub wilson_95: (f64, f64),
}

#[derive(Debug, Clone, PartialEq)]
pub struct CalibrationSummary {
    pub sample_count: usize, pub brier_score: f64,
    pub expected_calibration_error: f64, pub bins: Vec<CalibrationBin>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ValidationError {
    EmptySample, TooFewCalibrationCases, InvalidBinCount, InvalidProbability,
    RaggedRatings, TooFewRaters, InvalidRatingLabel, TooFewCategories,
    UndefinedChanceAgreement,
}

impl fmt::Display for ValidationError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for ValidationError {}

fn wilson_interval(successes: usize, count: usize) -> (f64, f64) {
    let n = count as f64;
    let p = successes as f64 / n;
    let z2 = WILSON_Z_95 * WILSON_Z_95;
    let denominator = 1.0 + z2 / n;
    let center = (p + z2 / (2.0 * n)) / denominator;
    let radius = WILSON_Z_95
        * (p * (1.0 - p) / n + z2 / (4.0 * n * n)).sqrt() / denominator;
    ((center - radius).max(0.0), (center + radius).min(1.0))
}

/// Independently compute Brier score, equal-width ECE, and bin Wilson intervals.
pub fn calibration_metrics(
    cases: &[CalibrationCase], bin_count: usize,
) -> Result<CalibrationSummary, ValidationError> {
    if cases.is_empty() { return Err(ValidationError::EmptySample); }
    if !(1..=1000).contains(&bin_count) { return Err(ValidationError::InvalidBinCount); }
    if cases.len() < 2 { return Err(ValidationError::TooFewCalibrationCases); }
    if cases.iter().any(|c| !c.probability.is_finite() || !(0.0..=1.0).contains(&c.probability)) {
        return Err(ValidationError::InvalidProbability);
    }
    let n = cases.len() as f64;
    let brier_score = cases.iter().map(|c| {
        let y = if c.outcome { 1.0 } else { 0.0 };
        (c.probability - y).powi(2)
    }).sum::<f64>() / n;
    let mut groups: Vec<Vec<&CalibrationCase>> = (0..bin_count).map(|_| Vec::new()).collect();
    for case in cases {
        let index = ((case.probability * bin_count as f64) as usize).min(bin_count - 1);
        groups[index].push(case);
    }
    let mut expected_calibration_error = 0.0;
    let mut bins = Vec::new();
    for (index, group) in groups.iter().enumerate() {
        if group.is_empty() { continue; }
        let count = group.len();
        let mean_probability = group.iter().map(|c| c.probability).sum::<f64>() / count as f64;
        let successes = group.iter().filter(|c| c.outcome).count();
        let observed_rate = successes as f64 / count as f64;
        expected_calibration_error += count as f64 / n * (mean_probability - observed_rate).abs();
        bins.push(CalibrationBin {
            index, count, mean_probability, observed_rate,
            wilson_95: wilson_interval(successes, count),
        });
    }
    Ok(CalibrationSummary { sample_count: cases.len(), brier_score,
        expected_calibration_error, bins })
}

#[derive(Debug, Clone, PartialEq)]
pub struct AgreementSummary {
    pub item_count: usize, pub rater_count: usize,
    pub observed_agreement: f64, pub expected_agreement: f64, pub fleiss_kappa: f64,
}

/// Independently compute Fleiss' kappa for a complete item-by-rater matrix.
pub fn fleiss_kappa(ratings: &[Vec<String>]) -> Result<AgreementSummary, ValidationError> {
    if ratings.is_empty() { return Err(ValidationError::EmptySample); }
    let rater_count = ratings[0].len();
    if rater_count < 2 { return Err(ValidationError::TooFewRaters); }
    if ratings.iter().any(|row| row.len() != rater_count) {
        return Err(ValidationError::RaggedRatings);
    }
    if ratings.iter().flatten().any(|label| label.trim().is_empty()) {
        return Err(ValidationError::InvalidRatingLabel);
    }
    let categories: BTreeSet<&str> = ratings.iter()
        .flat_map(|row| row.iter().map(String::as_str)).collect();
    if categories.len() < 2 { return Err(ValidationError::TooFewCategories); }
    let mut marginal: BTreeMap<&str, usize> = categories.iter().map(|c| (*c, 0)).collect();
    let mut agreements = Vec::with_capacity(ratings.len());
    for row in ratings {
        let mut counts: BTreeMap<&str, usize> = categories.iter().map(|c| (*c, 0)).collect();
        for label in row {
            *counts.get_mut(label.as_str()).expect("category collected") += 1;
            *marginal.get_mut(label.as_str()).expect("category collected") += 1;
        }
        let sum_squares = counts.values().map(|v| v * v).sum::<usize>() as f64;
        let r = rater_count as f64;
        agreements.push((sum_squares - r) / (r * (r - 1.0)));
    }
    let total = (ratings.len() * rater_count) as f64;
    let expected = marginal.values().map(|v| (*v as f64 / total).powi(2)).sum::<f64>();
    let denominator = 1.0 - expected;
    if denominator.abs() <= f64::EPSILON {
        return Err(ValidationError::UndefinedChanceAgreement);
    }
    let observed = agreements.iter().sum::<f64>() / agreements.len() as f64;
    Ok(AgreementSummary {
        item_count: ratings.len(), rater_count, observed_agreement: observed,
        expected_agreement: expected, fleiss_kappa: (observed - expected) / denominator,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn close(a: f64, b: f64) { assert!((a-b).abs() < 1e-12, "{a} != {b}"); }

    #[test]
    fn perfect_forecasts_have_zero_brier_and_ece() {
        let cases = [
            CalibrationCase { probability: 1.0, outcome: true },
            CalibrationCase { probability: 0.0, outcome: false },
        ];
        let result = calibration_metrics(&cases, 10).unwrap();
        close(result.brier_score, 0.0);
        close(result.expected_calibration_error, 0.0);
    }

    #[test]
    fn known_truth_brier_ece_and_wilson_match_hand_calculation() {
        let cases = [
            CalibrationCase { probability: 0.9, outcome: true },
            CalibrationCase { probability: 0.8, outcome: false },
        ];
        let result = calibration_metrics(&cases, 1).unwrap();
        close(result.brier_score, 0.325);
        close(result.expected_calibration_error, 0.35);
        assert_eq!(result.bins.len(), 1);
        assert!(result.bins[0].wilson_95.0 <= 0.5 && result.bins[0].wilson_95.1 >= 0.5);
    }

    #[test]
    fn rejects_invalid_calibration_inputs() {
        assert_eq!(calibration_metrics(&[], 2), Err(ValidationError::EmptySample));
        let one = [CalibrationCase { probability: 0.5, outcome: true }];
        assert_eq!(calibration_metrics(&one, 2), Err(ValidationError::TooFewCalibrationCases));
        assert_eq!(calibration_metrics(&one, 0), Err(ValidationError::InvalidBinCount));
        for p in [f64::NAN, f64::INFINITY, -0.01, 1.01] {
            let bad = [
                CalibrationCase { probability: p, outcome: true },
                CalibrationCase { probability: 0.5, outcome: false },
            ];
            assert_eq!(calibration_metrics(&bad, 2), Err(ValidationError::InvalidProbability));
        }
    }

    #[test]
    fn fleiss_kappa_matches_hand_calculated_reference() {
        let ratings = vec![
            vec!["yes", "yes", "yes"], vec!["no", "no", "no"],
            vec!["yes", "yes", "no"], vec!["no", "no", "no"],
        ].into_iter().map(|row| row.into_iter().map(str::to_owned).collect())
          .collect::<Vec<Vec<String>>>();
        let result = fleiss_kappa(&ratings).unwrap();
        close(result.observed_agreement, 5.0/6.0);
        close(result.expected_agreement, 37.0/72.0);
        close(result.fleiss_kappa, 23.0/35.0);
    }

    #[test]
    fn fleiss_kappa_rejects_ragged_single_category_and_empty_labels() {
        let ragged = vec![vec!["a".into(), "b".into()], vec!["a".into()]];
        assert_eq!(fleiss_kappa(&ragged), Err(ValidationError::RaggedRatings));
        let one = vec![vec!["a".into(), "a".into()], vec!["a".into(), "a".into()]];
        assert_eq!(fleiss_kappa(&one), Err(ValidationError::TooFewCategories));
        let empty = vec![vec!["a".into(), " ".into()], vec!["b".into(), "a".into()]];
        assert_eq!(fleiss_kappa(&empty), Err(ValidationError::InvalidRatingLabel));
    }
}
