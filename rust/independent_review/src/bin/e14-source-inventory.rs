//! Generate and verify a commit-bound inventory of all Lean source files.
use imia_independent_review::e14_source_inventory::{
    build_source_inventory, validate_source_inventory,
};
use std::{
    env, fs,
    path::Path,
    process::{self, Command},
};

fn main() {
    let args: Vec<_> = env::args_os().collect();
    if args.len() != 3 {
        eprintln!("usage: e14-source-inventory <formal/lean-source-root> <output-json>");
        process::exit(2);
    }
    let root = Path::new(&args[1]);
    let output = Path::new(&args[2]);
    let commit = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(["rev-parse", "HEAD"])
        .output()
        .unwrap_or_else(|error| {
            eprintln!("E14_SOURCE_INVENTORY: cannot execute git: {error}");
            process::exit(2);
        });
    if !commit.status.success() {
        eprintln!("E14_SOURCE_INVENTORY: git rev-parse HEAD failed");
        process::exit(2);
    }
    let commit = String::from_utf8_lossy(&commit.stdout).trim().to_owned();
    let result = build_source_inventory(root, &commit).and_then(|manifest| {
        let count = validate_source_inventory(&manifest, root, &commit)?;
        let bytes = serde_json::to_vec_pretty(&manifest).map_err(|e| e.to_string())?;
        fs::write(output, bytes).map_err(|e| format!("write {}: {e}", output.display()))?;
        Ok(count)
    });
    match result {
        Ok(count) => println!(
            "{{\"schema\":\"imia.e14.lean-source-inventory.v1\",\"valid\":true,\"source_commit\":\"{commit}\",\"files\":{count}}}"
        ),
        Err(error) => {
            eprintln!("E14_SOURCE_INVENTORY: FAIL: {error}");
            process::exit(2);
        }
    }
}
