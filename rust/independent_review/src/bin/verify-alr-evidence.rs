use imia_independent_review::alr_evidence::verify_alr_evidence_bundle;
use serde_json::Value;
use std::{
    env, fs,
    io::{self, Read},
    process,
};

#[rustfmt::skip]
fn main() {
    let args: Vec<String> = env::args().collect();
    let input = if args.len() == 2 {
        match fs::read_to_string(&args[1]) {
            Ok(s) => s,
            Err(e) => {
                eprintln!("{e}");
                process::exit(64);
            }
        }
    } else if args.len() == 1 {
        let mut s = String::new();
        if let Err(e) = io::stdin().read_to_string(&mut s) {
            eprintln!("{e}");
            process::exit(64);
        }
        s
    } else {
        eprintln!("Usage: verify-alr-evidence [bundle.json] (or provide JSON on stdin)");
        process::exit(64);
    };

    let parsed: Value = match serde_json::from_str(&input) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("INVALID_JSON: {e}");
            process::exit(2);
        }
    };
    match verify_alr_evidence_bundle(&parsed) {
        Ok(verdict) => println!("{}", serde_json::to_string_pretty(&verdict).unwrap()),
        Err(error) => {
            println!(
                "{}",
                serde_json::json!({"valid":false,"evidence_status":"REJECTED","error":error})
            );
            process::exit(2);
        }
    }
}
