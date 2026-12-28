//! Validate E14 Lean exporter records against commit-bound source bytes.
use imia_independent_review::{
    e14_dependency_export::validate_e14_source_slices,
    e14_source_inventory::validate_source_inventory,
};
use serde_json::Value;
use std::{
    env, fs,
    path::Path,
    process::{self, Command},
};

fn usage() -> ! {
    eprintln!(
        "usage: verify-e14-dependency-export <lean-export-log> <source-inventory.json> <lean-source-root>"
    );
    process::exit(2);
}

fn main() {
    let mut args = env::args_os().skip(1);
    let Some(log_path) = args.next() else {
        usage();
    };
    let Some(inventory_path) = args.next() else {
        usage();
    };
    let Some(source_root) = args.next() else {
        usage();
    };
    if args.next().is_some() {
        eprintln!("unexpected extra argument");
        process::exit(2);
    }

    let result = (|| {
        let source_root = Path::new(&source_root);
        let commit = Command::new("git")
            .arg("-C")
            .arg(source_root)
            .args(["rev-parse", "HEAD"])
            .output()
            .map_err(|error| format!("cannot execute git rev-parse: {error}"))?;
        if !commit.status.success() {
            return Err("git rev-parse HEAD failed for Lean source root".to_owned());
        }
        let commit = String::from_utf8(commit.stdout)
            .map_err(|error| format!("git returned a non-UTF-8 commit SHA: {error}"))?;
        let commit = commit.trim();

        let log = fs::read_to_string(log_path).map_err(|error| error.to_string())?;
        let inventory: Value =
            serde_json::from_slice(&fs::read(inventory_path).map_err(|error| error.to_string())?)
                .map_err(|error| format!("invalid source inventory JSON: {error}"))?;
        let inventory_files =
            validate_source_inventory(&inventory, source_root, commit)?;
        let records = validate_e14_source_slices(&log, &inventory, source_root)?;
        Ok((records, inventory_files))
    })();

    match result {
        Ok((records, inventory_files)) => println!(
            "{{\"schema\":\"imia.lean.dependency-closure.v1\",\"valid\":true,\"records\":{records},\"inventory_files\":{inventory_files},\"source_binding\":\"git-head-verified-sha256-source-slice-reconstruction\"}}"
        ),
        Err(error) => {
            eprintln!("E14_DEPENDENCY_EXPORT: FAIL: {error}");
            process::exit(2);
        }
    }
}
