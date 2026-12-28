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

fn git_output(root: &Path, args: &[&str]) -> Result<Vec<u8>, String> {
    let output = std::process::Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .output()
        .map_err(|e| format!("cannot execute git {}: {e}", args.join(" ")))?;
    if !output.status.success() {
        return Err(format!(
            "git {} failed: {}",
            args.join(" "),
            String::from_utf8_lossy(&output.stderr).trim()
        ));
    }
    Ok(output.stdout)
}

/// Return committed Lean paths and blob bytes, rejecting any divergence from
/// the checked-out source tree. Git object IDs, not working-tree reads, define
/// the bytes entered into the inventory.
fn committed_lean_sources(
    source_root: &Path,
    expected_commit: &str,
) -> Result<Vec<(String, Vec<u8>)>, String> {
    let root_output = git_output(source_root, &["rev-parse", "--show-toplevel"])?;
    let repository_root = PathBuf::from(
        String::from_utf8(root_output)
            .map_err(|e| format!("Git repository root is not UTF-8: {e}"))?
            .trim(),
    );
    let repository_root = fs::canonicalize(repository_root)
        .map_err(|e| format!("cannot canonicalize Git repository root: {e}"))?;
    let source_root = fs::canonicalize(source_root)
        .map_err(|e| format!("cannot canonicalize source root: {e}"))?;
    let prefix = source_root
        .strip_prefix(&repository_root)
        .map_err(|_| "source root is outside its Git repository".to_owned())?;
    let prefix = relative_name(prefix)?;
    let head = git_output(&repository_root, &["rev-parse", "HEAD"])?;
    let head = String::from_utf8(head).map_err(|e| format!("Git HEAD is not UTF-8: {e}"))?;
    if head.trim() != expected_commit {
        return Err("source inventory commit does not match Git HEAD".into());
    }

    let tree = if prefix.is_empty() {
        git_output(&repository_root, &["ls-tree", "-r", "-z", "HEAD"])?
    } else {
        git_output(
            &repository_root,
            &["ls-tree", "-r", "-z", "HEAD", "--", &prefix],
        )?
    };
    let mut committed = Vec::new();
    for entry in tree
        .split(|byte| *byte == 0)
        .filter(|entry| !entry.is_empty())
    {
        let tab = entry
            .iter()
            .position(|byte| *byte == b'\t')
            .ok_or("malformed git ls-tree entry")?;
        let metadata = std::str::from_utf8(&entry[..tab])
            .map_err(|e| format!("Git tree metadata is not UTF-8: {e}"))?;
        let path_bytes = &entry[tab + 1..];
        if !path_bytes.ends_with(b".lean") {
            continue;
        }
        let repository_path = std::str::from_utf8(path_bytes)
            .map_err(|e| format!("committed Lean path is not UTF-8: {e}"))?;
        let path = if prefix.is_empty() {
            repository_path
        } else {
            repository_path
                .strip_prefix(&format!("{prefix}/"))
                .ok_or_else(|| {
                    format!("Git returned a path outside source root: {repository_path}")
                })?
        };
        if path.split('/').any(|component| component == ".lake") {
            continue;
        }
        let mut fields = metadata.split_whitespace();
        let mode = fields.next().ok_or("missing Git tree mode")?;
        let kind = fields.next().ok_or("missing Git tree object type")?;
        let object = fields.next().ok_or("missing Git tree object ID")?;
        if kind != "blob" || (mode != "100644" && mode != "100755") {
            return Err(format!(
                "committed Lean source is not a regular blob: {path}"
            ));
        }
        let bytes = git_output(&repository_root, &["cat-file", "blob", object])?;
        committed.push((path.to_owned(), bytes));
    }
    committed.sort_by(|a, b| a.0.cmp(&b.0));
    if committed.is_empty() {
        return Err("Lean source inventory is empty".into());
    }

    let mut working_paths = Vec::new();
    collect(&source_root, &source_root, &mut working_paths)?;
    let mut working_names = working_paths
        .iter()
        .map(|path| relative_name(path))
        .collect::<Result<Vec<_>, _>>()?;
    working_names.sort();
    let committed_names: Vec<_> = committed.iter().map(|(path, _)| path.clone()).collect();
    if working_names != committed_names {
        return Err("working-tree Lean source set does not match Git HEAD".into());
    }

    for (path, committed_bytes) in &committed {
        let working_bytes = fs::read(source_root.join(path))
            .map_err(|e| format!("cannot read working-tree source {path}: {e}"))?;
        if working_bytes != *committed_bytes {
            return Err(format!("working-tree source differs from Git HEAD: {path}"));
        }
    }
    Ok(committed)
}

/// Build a deterministic manifest from Git HEAD blobs after checking the working tree.
pub fn build_source_inventory(source_root: &Path, source_commit: &str) -> Result<Value, String> {
    if source_commit.len() != 40
        || !source_commit
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err("source_commit must be a full lowercase 40-character Git SHA".into());
    }
    let sources = committed_lean_sources(source_root, source_commit)?;
    let records = sources
        .into_iter()
        .map(|(path, bytes)| {
            json!({
                "path": path,
                "size_bytes": bytes.len(),
                "sha256": sha256(&bytes)
            })
        })
        .collect::<Vec<_>>();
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

    fn git(repo: &Path, args: &[&str]) -> std::process::Output {
        let output = std::process::Command::new("git")
            .arg("-C")
            .arg(repo)
            .args(args)
            .output()
            .unwrap();
        assert!(
            output.status.success(),
            "git {} failed: {}",
            args.join(" "),
            String::from_utf8_lossy(&output.stderr)
        );
        output
    }

    fn cleanup_repo(source_root: &Path) {
        fs::remove_dir_all(source_root.parent().unwrap().parent().unwrap()).unwrap();
    }

    fn fixture() -> (PathBuf, String) {
        let repo = std::env::temp_dir().join(format!(
            "imia-e14-inventory-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let root = repo.join("formal/lean");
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
        fs::create_dir_all(root.join("Nested/.lake/cache")).unwrap();
        fs::write(
            root.join("Nested/.lake/cache/Generated.lean"),
            "def nested_generated := 100\\n",
        )
        .unwrap();
        git(&repo, &["init"]);
        git(
            &repo,
            &["config", "user.email", "imia-tests@example.invalid"],
        );
        git(&repo, &["config", "user.name", "IMIA Test"]);
        git(&repo, &["add", "formal/lean"]);
        git(&repo, &["commit", "-m", "fixture"]);
        let commit = String::from_utf8(git(&repo, &["rev-parse", "HEAD"]).stdout)
            .unwrap()
            .trim()
            .to_owned();
        (root, commit)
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
        cleanup_repo(&root);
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
            .contains("differs"));
        cleanup_repo(&root);
    }

    #[test]
    fn rejects_missing_and_unlisted_sources() {
        let (root, commit) = fixture();
        let manifest = build_source_inventory(&root, &commit).unwrap();
        fs::remove_file(root.join("A.lean")).unwrap();
        assert!(validate_source_inventory(&manifest, &root, &commit).is_err());
        fs::write(root.join("C.lean"), "def c := 3\n").unwrap();
        assert!(validate_source_inventory(&manifest, &root, &commit).is_err());
        cleanup_repo(&root);
    }


    #[test]
    fn rejects_untracked_lean_source() {
        let (root, commit) = fixture();
        fs::write(root.join("Untracked.lean"), "def untracked := 1\n").unwrap();
        let error = build_source_inventory(&root, &commit).unwrap_err();
        assert!(error.contains("source set does not match Git HEAD"));
        cleanup_repo(&root);
    }

    #[test]
    fn rejects_unsorted_or_duplicate_paths() {
        let (root, commit) = fixture();
        let mut manifest = build_source_inventory(&root, &commit).unwrap();
        manifest["files"].as_array_mut().unwrap().reverse();
        assert!(validate_source_inventory(&manifest, &root, &commit)
            .unwrap_err()
            .contains("sorted"));
        cleanup_repo(&root);
    }
}
