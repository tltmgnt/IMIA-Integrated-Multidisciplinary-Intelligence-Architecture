//! Fail-closed validator for IMIA's three-language assurance manifest.
use imia_independent_review::assurance_manifest::validate_assurance_manifest;
use serde_json::Value;
use std::{env, fs, process};

fn main() {
    let Some(path) = env::args_os().nth(1) else {
        eprintln!("usage: verify-three-language-assurance <manifest.json>");
        process::exit(2);
    };
    let result = fs::read(path)
        .map_err(|error| error.to_string())
        .and_then(|bytes| {
            serde_json::from_slice::<Value>(&bytes).map_err(|error| error.to_string())
        })
        .and_then(|document| validate_assurance_manifest(&document));
    match result {
        Ok(()) => println!(r#"{{"schema":"imia.three_language_assurance.v1","valid":true}}"#),
        Err(error) => {
            eprintln!("THREE_LANGUAGE_ASSURANCE: FAIL: {error}");
            process::exit(2);
        }
    }
}
