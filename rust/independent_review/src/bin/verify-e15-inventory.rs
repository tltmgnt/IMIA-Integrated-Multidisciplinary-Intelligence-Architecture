//! Independently verify an E14 source inventory against Git objects.
use imia_independent_review::e15_inventory_verifier::verify_e14_inventory_independently;
use serde_json::Value;
use std::{env, fs, path::Path, process};

fn main() {
    let args: Vec<_> = env::args_os().collect();
    if args.len() != 3 {
        eprintln!("usage: verify-e15-inventory <source-inventory.json> <lean-source-root>");
        process::exit(2);
    }
    let result = (|| {
        let manifest: Value =
            serde_json::from_slice(&fs::read(&args[1]).map_err(|error| error.to_string())?)
                .map_err(|error| format!("invalid inventory JSON: {error}"))?;
        verify_e14_inventory_independently(&manifest, Path::new(&args[2]))
    })();
    match result {
        Ok(files) => println!(
            "{{\"schema\":\"imia.e15.independent-source-inventory.v1\",\"valid\":true,\"files\":{files},\"verification\":\"independent-git-tree-and-batch-blob-reconstruction\"}}"
        ),
        Err(error) => {
            eprintln!("E15_INVENTORY_VERIFY: FAIL: {error}");
            process::exit(2);
        }
    }
}
