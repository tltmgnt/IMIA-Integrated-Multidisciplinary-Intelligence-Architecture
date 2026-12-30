use imia_independent_review::alr_signature::verify_alr_evidence_signature;
use serde_json::Value;
use std::{env, fs, process};

#[rustfmt::skip]
fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 4 {
        eprintln!("Usage: verify-alr-evidence-signature <bundle.json> <trusted-public-key-hex> <signature-hex>");
        process::exit(64);
    }
    let input = match fs::read_to_string(&args[1]) {
        Ok(value) => value,
        Err(error) => {
            eprintln!("INPUT_ERROR: {error}");
            process::exit(64);
        }
    };
    let bundle: Value = match serde_json::from_str(&input) {
        Ok(value) => value,
        Err(error) => {
            eprintln!("INVALID_JSON: {error}");
            process::exit(2);
        }
    };
    match verify_alr_evidence_signature(&bundle, &args[2], &args[3]) {
        Ok(verdict) => println!("{}", serde_json::to_string_pretty(&verdict).unwrap()),
        Err(error) => {
            println!(
                "{}",
                serde_json::json!({"valid":false,"authentication":"REJECTED","error":error})
            );
            process::exit(2);
        }
    }
}
