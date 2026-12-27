use imia_independent_review::certificate::verify_certificate;
use std::{env, path::Path, process};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 3 {
        eprintln!("Usage: verify-evidence-certificate <repository-root> <certificate.json>");
        process::exit(64);
    }
    match verify_certificate(Path::new(&args[1]), Path::new(&args[2])) {
        Ok(()) => {
            println!("CERTIFICATE_INTEGRITY: PASS");
            println!("EVIDENCE_SCOPE: VERIFIED_AS_DECLARED");
            println!("CLAIM_PROMOTION: NONE");
            println!("MATHEMATICAL_VALIDITY: NOT_ASSESSED");
            println!("HUMAN_GOVERNANCE: REQUIRED");
        }
        Err(error) => {
            eprintln!("CERTIFICATE_INTEGRITY: FAIL ({error:?})");
            process::exit(2);
        }
    }
}
