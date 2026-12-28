//! Commit-bound SHA-256 inventory of the Lean source tree.
//! The manifest is reproducible evidence about checked-out bytes, not proof validity.
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::{Path, PathBuf},
};

pub const SOURCE_INVENTORY_SCHEMA: &str = "imia.e14.lean-source-inventory.v1";

fn sha256(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn collect(root: &Path, dir: &Path, files: &mut Vec<PathBuf>) -> Result<(), String> {
    let entries = fs::read_dir(dir).map_err(|e| format!("read {}: {e}", dir.display()))?;
    for entry in entries {
        let entry = entry.map_err(|e| format!("read directory entry: {e}"))?;
        let path = entry.path();
        let kind = entry
            .file_type()
            .map_err(|e| format!("stat {}: {e}", path.display()))?;
        if kind.is_symlink() {
            return Err(format!(
                "symlink is not permitted in Lean source inventory: {}",
                path.display()
            ));
        }
        // Lake materializes third-party packages and generated build data here.
        // They are not repository-owned Lean sources and must not enter this
        // commit-bound inventory. Symlinks are still rejected before this check.
        if kind.is_dir() && entry.file_name() == ".lake" {
            continue;
        }
        if kind.is_dir() {
            collect(root, &path, files)?;
        } else if kind.is_file() && path.extension().is_some_and(|ext| ext == "lean") {
            files.push(
                path.strip_prefix(root)
                    .map_err(|e| e.to_string())?
                    .to_path_buf(),
            );
        }
    }
    Ok(())
}

fn relative_name(path: &Path) -> Result<String, String> {
    let value = path.to_str().ok_or("source path is not valid UTF-8")?;
    Ok(value.replace('\\', "/"))
}

/// Build a deterministic manifest for every .lean file beneath source_root.
pub fn build_source_inventory(source_root: &Path, source_commit: &str) -> Result<Value, String> {
    if source_commit.len() != 40
        || !source_commit
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err("source_commit must be a full lowercase 40-character Git SHA".into());
    }
    let mut paths = Vec::new();
    collect(source_root, source_root, &mut paths)?;
    // Sort by the exact normalized representation stored in the manifest.
    // PathBuf's component ordering is not always the same as string ordering
    // (for example, "a-" versus "a/"), which the validator enforces.
    paths.sort_by_key(|path| path.to_string_lossy().replace('\\\\', "/"));
    if paths.is_empty() {
        return Err("Lean source inventory is empty".into());
    }
    let mut records = Vec::with_capacity(paths.len());
    for path in paths {
        let full = source_root.join(&path);
        let bytes = fs::read(&full).map_err(|e| format!("read {}: {e}", full.display()))?;
        records.push(json!({
            "path": relative_name(&path)?,
            "size_bytes": bytes.len(),
            "sha256": sha256(&bytes)
        }));
    }
    Ok(json!({
        "schema": SOURCE_INVENTORY_SCHEMA,
        "source_commit": source_commit,
        "source_root": "formal/lean",
        "files": records
    }))
}

/// Validate manifest shape, commit identity, exact file set, sizes, and content hashes.
pub fn validate_source_inventory(
    manifest: &Value,
    source_root: &Path,
    expected_commit: &str,
) -> Result<usize, String> {
    if manifest.get("schema").and_then(Value::as_str) != Some(SOURCE_INVENTORY_SCHEMA) {
        return Err("unsupported E14 source inventory schema".into());
    }
    if manifest.get("source_commit").and_then(Value::as_str) != Some(expected_commit) {
        return Err("source inventory commit does not match checked-out commit".into());
    }
    let listed = manifest
        .get("files")
        .and_then(Value::as_array)
        .ok_or("files must be an array")?;
    if listed.is_empty() {
        return Err("source inventory is empty".into());
    }
    let mut paths = Vec::with_capacity(listed.len());
    for item in listed {
        let path = item
            .get("path")
            .and_then(Value::as_str)
            .filter(|s| !s.is_empty())
            .ok_or("inventory path must be a non-empty string")?;
        let relative = Path::new(path);
        if relative.is_absolute()
            || relative
                .components()
                .any(|c| !matches!(c, std::path::Component::Normal(_)))
            || !path.ends_with(".lean")
        {
            return Err(format!("unsafe or invalid Lean source path: {path}"));
        }
        let size = item
            .get("size_bytes")
            .and_then(Value::as_u64)
            .ok_or("size_bytes must be an unsigned integer")?;
        let digest = item
            .get("sha256")
            .and_then(Value::as_str)
            .ok_or("sha256 must be a string")?;
        if digest.len() != 64
            || !digest
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        {
            return Err(format!("invalid SHA-256 for {path}"));
        }
        paths.push((path.to_owned(), size, digest.to_owned()));
    }
    if paths.windows(2).any(|pair| pair[0].0 >= pair[1].0) {
        return Err("source paths must be unique and lexicographically sorted".into());
    }
    let rebuilt = build_source_inventory(source_root, expected_commit)?;
    let actual = rebuilt
        .get("files")
        .and_then(Value::as_array)
        .ok_or("internal inventory error")?;
    if actual.len() != paths.len() {
        return Err("source inventory file set does not match checkout".into());
    }
    for (expected, actual) in paths.iter().zip(actual) {
        if actual.get("path").and_then(Value::as_str) != Some(expected.0.as_str())
            || actual.get("size_bytes").and_then(Value::as_u64) != Some(expected.1)
            || actual.get("sha256").and_then(Value::as_str) != Some(expected.2.as_str())
        {
            return Err(format!("source inventory mismatch for {}", expected.0));
        }
    }
    Ok(paths.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        fs,
        time::{SystemTime, UNIX_EPOCH},
    };

    fn fixture() -> (PathBuf, String) {
        let root = std::env::temp_dir().join(format!(
            "imia-e14-inventory-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir_all(root.join("Nested")).unwrap();
        fs::write(root.join("A.lean"), "theorem a : True := trivial\n").unwrap();
        fs::write(root.join("Nested/B.lean"), "def b := 2\n").unwrap();
        fs::write(root.join("ignored.txt"), "not Lean").unwrap();
        // This pair distinguishes PathBuf component ordering from the
        // normalized manifest's lexicographic string ordering.
        fs::create_dir_all(root.join("a")).unwrap();
        fs::write(root.join("a/B.lean"), "def nested := 1\\n").unwrap();
        fs::write(root.join("a-C.lean"), "def sibling := 2\\n").unwrap();
        fs::create_dir_all(root.join(".lake/packages/dependency")).unwrap();
        fs::write(
            root.join(".lake/packages/dependency/Generated.lean"),
            "def generated := 99\\n",
        )
        .unwrap();
        (root, "a".repeat(40))
    }

    #[test]
    fn inventory_is_deterministic_and_verifies_exact_sources() {
        let (root, commit) = fixture();
        let a = build_source_inventory(&root, &commit).unwrap();
        let b = build_source_inventory(&root, &commit).unwrap();
        assert_eq!(a, b);
        assert_eq!(validate_source_inventory(&a, &root, &commit).unwrap(), 4);
        assert_eq!(a["files"].as_array().unwrap().len(), 4);
        assert!(a.to_string().contains("A.lean"));
        assert!(!a.to_string().contains("Generated.lean"));
        let listed: Vec<&str> = a["files"]
            .as_array()
            .unwrap()
            .iter()
            .map(|entry| entry["path"].as_str().unwrap())
            .collect();
        assert!(listed.windows(2).all(|pair| pair[0] < pair[1]));
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn rejects_commit_mismatch_and_modified_source() {
        let (root, commit) = fixture();
        let manifest = build_source_inventory(&root, &commit).unwrap();
        assert!(validate_source_inventory(&manifest, &root, &"b".repeat(40))
            .unwrap_err()
            .contains("commit"));
        fs::write(root.join("A.lean"), "changed\n").unwrap();
        assert!(validate_source_inventory(&manifest, &root, &commit)
            .unwrap_err()
            .contains("mismatch"));
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn rejects_missing_and_unlisted_sources() {
        let (root, commit) = fixture();
        let manifest = build_source_inventory(&root, &commit).unwrap();
        fs::remove_file(root.join("A.lean")).unwrap();
        assert!(validate_source_inventory(&manifest, &root, &commit).is_err());
        fs::write(root.join("C.lean"), "def c := 3\n").unwrap();
        assert!(validate_source_inventory(&manifest, &root, &commit).is_err());
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn rejects_unsorted_or_duplicate_paths() {
        let (root, commit) = fixture();
        let mut manifest = build_source_inventory(&root, &commit).unwrap();
        manifest["files"].as_array_mut().unwrap().reverse();
        assert!(validate_source_inventory(&manifest, &root, &commit)
            .unwrap_err()
            .contains("sorted"));
        fs::remove_dir_all(root).unwrap();
    }
}
