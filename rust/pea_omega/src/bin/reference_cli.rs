//! JSON-lines-independent reference adapter used by Python/Rust differential tests.
use imia_pea_omega::independent_validation::{
    calibration_metrics, fleiss_kappa, CalibrationCase,
};
use serde_json::{json, Value};
use std::io::{self, Read};

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(2);
    }
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let request: Value = serde_json::from_str(&input)?;
    let scenarios = request["calibration_scenarios"]
        .as_array().ok_or("calibration_scenarios must be an array")?;
    let mut calibration = Vec::new();
    for scenario in scenarios {
        let name = scenario["name"].as_str().ok_or("scenario name missing")?;
        let bins = scenario["bins"].as_u64().ok_or("bins missing")? as usize;
        let cases = scenario["cases"].as_array().ok_or("cases missing")?
            .iter().map(|case| {
                Ok(CalibrationCase {
                    probability: case["probability"].as_f64().ok_or("probability missing")?,
                    outcome: case["outcome"].as_bool().ok_or("outcome must be boolean")?,
                })
            }).collect::<Result<Vec<_>, Box<dyn std::error::Error>>>()?;
        let result = calibration_metrics(&cases, bins)?;
        calibration.push(json!({
            "name": name,
            "sample_count": result.sample_count,
            "brier_score": result.brier_score,
            "expected_calibration_error": result.expected_calibration_error,
            "bins": result.bins.iter().map(|bin| json!({
                "bin": bin.index, "count": bin.count,
                "mean_probability": bin.mean_probability,
                "observed_rate": bin.observed_rate,
                "observed_rate_wilson_95": [bin.wilson_95.0, bin.wilson_95.1]
            })).collect::<Vec<_>>()
        }));
    }
    let rows = request["ratings"].as_array().ok_or("ratings must be an array")?;
    let ratings = rows.iter().map(|row| {
        row.as_array().ok_or("rating row must be an array")?
            .iter().map(|label| label.as_str().map(str::to_owned)
                .ok_or("rating label must be a string"))
            .collect::<Result<Vec<_>, _>>()
    }).collect::<Result<Vec<_>, _>>()?;
    let agreement = fleiss_kappa(&ratings)?;
    println!("{}", json!({
        "calibration": calibration,
        "agreement": {
            "item_count": agreement.item_count,
            "rater_count": agreement.rater_count,
            "observed_agreement": agreement.observed_agreement,
            "expected_agreement": agreement.expected_agreement,
            "fleiss_kappa": agreement.fleiss_kappa
        }
    }));
    Ok(())
}
