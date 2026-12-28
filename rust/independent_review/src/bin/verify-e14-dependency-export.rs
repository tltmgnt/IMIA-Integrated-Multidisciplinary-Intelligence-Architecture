//! Validate E14 Lean exporter records from a retained compiler log.
use imia_independent_review::e14_dependency_export::validate_e14_log;
use std::{env, fs, process};

fn main() {
    let Some(path) = env::args_os().nth(1) else {
        eprintln!("usage: verify-e14-dependency-export <lean-export-log>");
        process::exit(2);
    };
    let result = fs::read_to_string(path)
        .map_err(|error| error.to_string())
        .and_then(|log| validate_e14_log(&log));
    match result {
        Ok(count) => println!(
            "{{\"schema\":\"imia.lean.dependency-closure.v1\",\"valid\":true,\"records\":{count}}}"
        ),
        Err(error) => {
            eprintln!("E14_DEPENDENCY_EXPORT: FAIL: {error}");
            process::exit(2);
        }
    }
}
