//! E15 independent verifier for E14 commit-bound Lean source inventories.
//!
//! This implementation does not call the E14 inventory builder or validator.
//! It reconstructs the committed source set from Git tree objects and streams
//! blob objects through git cat-file --batch. It verifies manifest integrity,
//! not theorem correctness.
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs,
    io::Write,
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

const SCHEMA: &str = "imia.e14.lean-source-inventory.v1";

fn git(root: &Path, args: &[&str]) -> Result<Vec<u8>, String> {
    let output = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .output()
        .map_err(|error| format!("cannot execute git {}: {error}", args.join(" ")))?;
    if !output.status.success() {
        return Err(format!(
            "git {} failed: {}",
            args.join(" "),
            String::from_utf8_lossy(&output.stderr).trim()
        ));
    }
    Ok(output.stdout)
}

fn digest(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

fn valid_hex(value: &str, length: usize) -> bool {
    value.len() == length
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn read_batch(root: &Path, object_ids: &[String]) -> Result<Vec<Vec<u8>>, String> {
    let mut child = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(["cat-file", "--batch"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|error| format!("cannot start git cat-file --batch: {error}"))?;
    {
        let input = child.stdin.as_mut().ok_or("missing cat-file stdin")?;
        for object_id in object_ids {
            writeln!(input, "{object_id}").map_err(|error| error.to_string())?;
        }
    }
    let output = child
        .wait_with_output()
        .map_err(|error| format!("cannot collect cat-file output: {error}"))?;
    if !output.status.success() {
        return Err(format!(
            "git cat-file --batch failed: {}",
            String::from_utf8_lossy(&output.stderr).trim()
        ));
    }

    let mut cursor = 0usize;
    let mut blobs = Vec::with_capacity(object_ids.len());
    for expected_id in object_ids {
        let header_end = output.stdout[cursor..]
            .iter()
            .position(|byte| *byte == b'\n')
            .map(|offset| cursor + offset)
            .ok_or("truncated cat-file batch header")?;
        let header = std::str::from_utf8(&output.stdout[cursor..header_end])
            .map_err(|error| format!("invalid cat-file header: {error}"))?;
        let mut fields = header.split_whitespace();
        let actual_id = fields.next().ok_or("missing cat-file object ID")?;
        let kind = fields.next().ok_or("missing cat-file object type")?;
        let size = fields
            .next()
            .ok_or("missing cat-file object size")?
            .parse::<usize>()
            .map_err(|error| format!("invalid cat-file object size: {error}"))?;
        if fields.next().is_some() || actual_id != expected_id || kind != "blob" {
            return Err(format!("unexpected cat-file object header: {header}"));
        }
        cursor = header_end + 1;
        let end = cursor.checked_add(size).ok_or("blob size overflow")?;
        let bytes = output
            .stdout
            .get(cursor..end)
            .ok_or("truncated cat-file blob payload")?
            .to_vec();
        if output.stdout.get(end) != Some(&b'\n') {
            return Err("cat-file blob payload lacks record terminator".into());
        }
        cursor = end + 1;
        blobs.push(bytes);
    }
    if cursor != output.stdout.len() {
        return Err("unexpected trailing cat-file batch output".into());
    }
    Ok(blobs)
}

fn git_inventory(
    source_root: &Path,
    expected_commit: &str,
    expected_root: &str,
) -> Result<BTreeMap<String, (usize, String)>, String> {
    let repo_text = git(source_root, &["rev-parse", "--show-toplevel"])?;
    let repo = PathBuf::from(
        String::from_utf8(repo_text)
            .map_err(|error| error.to_string())?
            .trim(),
    );
    let repo = fs::canonicalize(repo).map_err(|error| error.to_string())?;
    let source_root = fs::canonicalize(source_root).map_err(|error| error.to_string())?;
    let prefix = source_root
        .strip_prefix(&repo)
        .map_err(|_| "source root is outside the Git repository")?;
    let prefix = prefix
        .to_str()
        .ok_or("source-root path is not UTF-8")?
        .replace('\\', "/");
    if prefix != expected_root {
        return Err("manifest source_root does not match the supplied repository path".into());
    }

    let object_format = String::from_utf8(git(&repo, &["rev-parse", "--show-object-format"])?)
        .map_err(|error| error.to_string())?;
    let object_width = match object_format.trim() {
        "sha1" => 40,
        "sha256" => 64,
        other => return Err(format!("unsupported Git object format: {other}")),
    };
    if !valid_hex(expected_commit, object_width) {
        return Err(format!(
            "commit ID does not match {object_format} object format"
        ));
    }
    let head = String::from_utf8(git(&repo, &["rev-parse", "HEAD"])?)
        .map_err(|error| error.to_string())?;
    if head.trim() != expected_commit {
        return Err("manifest commit is not the checked-out Git HEAD".into());
    }

    let tree = git(
        &repo,
        &["ls-tree", "-r", "-z", "--full-tree", expected_commit],
    )?;
    let mut entries: Vec<(String, String)> = Vec::new();
    for raw in tree
        .split(|byte| *byte == 0)
        .filter(|entry| !entry.is_empty())
    {
        let separator = raw
            .iter()
            .position(|byte| *byte == b'\t')
            .ok_or("malformed NUL-delimited Git tree record")?;
        let metadata = std::str::from_utf8(&raw[..separator])
            .map_err(|error| format!("invalid Git tree metadata: {error}"))?;
        let path_bytes = &raw[separator + 1..];
        if !path_bytes.ends_with(b".lean") {
            continue;
        }
        let repository_path = std::str::from_utf8(path_bytes)
            .map_err(|error| format!("Lean path is not UTF-8: {error}"))?;
        let relative = if prefix.is_empty() {
            repository_path
        } else if let Some(relative) = repository_path.strip_prefix(&format!("{prefix}/")) {
            relative
        } else {
            continue;
        };
        if relative.split('/').any(|component| component == ".lake") {
            continue;
        }
        let mut fields = metadata.split_whitespace();
        let mode = fields.next().ok_or("Git tree record has no mode")?;
        let kind = fields.next().ok_or("Git tree record has no type")?;
        let object_id = fields.next().ok_or("Git tree record has no object ID")?;
        if fields.next().is_some()
            || kind != "blob"
            || (mode != "100644" && mode != "100755")
            || !valid_hex(object_id, object_width)
        {
            return Err(format!("invalid committed Lean tree entry: {relative}"));
        }
        entries.push((relative.to_owned(), object_id.to_owned()));
    }
    entries.sort_by(|left, right| left.0.cmp(&right.0));
    if entries.is_empty() {
        return Err("Git tree contains no eligible Lean source files".into());
    }
    if entries.windows(2).any(|pair| pair[0].0 == pair[1].0) {
        return Err("Git tree contains duplicate Lean paths".into());
    }

    let object_ids: Vec<String> = entries.iter().map(|entry| entry.1.clone()).collect();
    let blobs = read_batch(&repo, &object_ids)?;
    let mut reconstructed = BTreeMap::new();
    for ((path, _), bytes) in entries.into_iter().zip(blobs) {
        reconstructed.insert(path, (bytes.len(), digest(&bytes)));
    }
    Ok(reconstructed)
}

/// Verify every path, size, and SHA-256 against Git objects at the exact HEAD.
/// No E14 builder or validator code is invoked.
pub fn verify_e14_inventory_independently(
    manifest: &Value,
    source_root: &Path,
) -> Result<usize, String> {
    if manifest.get("schema").and_then(Value::as_str) != Some(SCHEMA) {
        return Err("unsupported E14 source inventory schema".into());
    }
    let commit = manifest
        .get("source_commit")
        .and_then(Value::as_str)
        .ok_or("manifest source_commit must be a string")?;
    let listed_root = manifest
        .get("source_root")
        .and_then(Value::as_str)
        .ok_or("manifest source_root must be a string")?;
    let listed = manifest
        .get("files")
        .and_then(Value::as_array)
        .ok_or("manifest files must be an array")?;
    if listed.is_empty() {
        return Err("manifest file list is empty".into());
    }
    let mut supplied = BTreeMap::new();
    let mut previous: Option<&str> = None;
    for record in listed {
        let path = record
            .get("path")
            .and_then(Value::as_str)
            .filter(|path| !path.is_empty())
            .ok_or("manifest path must be a non-empty string")?;
        let parsed = Path::new(path);
        if parsed.is_absolute()
            || parsed
                .components()
                .any(|part| !matches!(part, std::path::Component::Normal(_)))
            || !path.ends_with(".lean")
            || path.split('/').any(|part| part == ".lake")
        {
            return Err(format!("unsafe or ineligible manifest path: {path}"));
        }
        if previous.is_some_and(|prior| prior >= path) {
            return Err("manifest paths are duplicated or not sorted".into());
        }
        previous = Some(path);
        let size = record
            .get("size_bytes")
            .and_then(Value::as_u64)
            .and_then(|size| usize::try_from(size).ok())
            .ok_or_else(|| format!("invalid size_bytes for {path}"))?;
        let hash = record
            .get("sha256")
            .and_then(Value::as_str)
            .ok_or_else(|| format!("missing SHA-256 for {path}"))?;
        if !valid_hex(hash, 64) {
            return Err(format!("malformed SHA-256 for {path}"));
        }
        if supplied
            .insert(path.to_owned(), (size, hash.to_owned()))
            .is_some()
        {
            return Err(format!("duplicate manifest path: {path}"));
        }
    }

    let reconstructed = git_inventory(source_root, commit, listed_root)?;
    if supplied.len() != reconstructed.len() {
        return Err(format!(
            "manifest has {} files but Git reconstructs {}",
            supplied.len(),
            reconstructed.len()
        ));
    }
    for (path, expected) in &reconstructed {
        match supplied.get(path) {
            Some(observed) if observed == expected => {}
            Some(_) => return Err(format!("manifest content binding mismatch: {path}")),
            None => return Err(format!("manifest omits committed source: {path}")),
        }
    }
    if supplied
        .keys()
        .any(|path| !reconstructed.contains_key(path))
    {
        return Err("manifest contains a path absent from the Git tree".into());
    }
    Ok(reconstructed.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::{
        fs,
        time::{SystemTime, UNIX_EPOCH},
    };

    fn run_git(root: &Path, args: &[&str]) -> String {
        let output = Command::new("git")
            .arg("-C")
            .arg(root)
            .args(args)
            .output()
            .unwrap();
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        String::from_utf8(output.stdout).unwrap().trim().to_owned()
    }

    fn fixture() -> (PathBuf, Value) {
        let repo = std::env::temp_dir().join(format!(
            "imia-e15-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let root = repo.join("formal/lean");
        fs::create_dir_all(root.join("Nested")).unwrap();
        fs::create_dir_all(root.join(".lake/packages/skip")).unwrap();
        fs::write(root.join("A.lean"), "theorem a : True := trivial\n").unwrap();
        fs::write(repo.join("formal/Other.lean"), "def outside := 1\n").unwrap();
        fs::write(root.join("Nested/B.lean"), "def b := 2\n").unwrap();
        fs::write(
            root.join(".lake/packages/skip/Generated.lean"),
            "def x := 0\n",
        )
        .unwrap();
        run_git(&repo, &["init"]);
        run_git(&repo, &["config", "user.email", "e15@example.invalid"]);
        run_git(&repo, &["config", "user.name", "E15 Fixture"]);
        run_git(&repo, &["add", "formal/lean"]);
        run_git(&repo, &["commit", "-m", "fixture"]);
        let commit = run_git(&repo, &["rev-parse", "HEAD"]);
        let manifest = json!({
            "schema": SCHEMA,
            "source_commit": commit,
            "source_root": "formal/lean",
            "files": [
                {"path":"A.lean","size_bytes":28,"sha256":digest(b"theorem a : True := trivial\n")},
                {"path":"Nested/B.lean","size_bytes":11,"sha256":digest(b"def b := 2\n")}
            ]
        });
        (root, manifest)
    }

    #[test]
    fn independently_reconstructs_git_blob_inventory() {
        let (root, manifest) = fixture();
        assert_eq!(
            verify_e14_inventory_independently(&manifest, &root).unwrap(),
            2
        );
        fs::remove_dir_all(root.parent().unwrap().parent().unwrap()).unwrap();
    }

    #[test]
    fn rejects_altered_digest_and_size() {
        let (root, mut manifest) = fixture();
        manifest["files"][0]["sha256"] = json!("0".repeat(64));
        assert!(verify_e14_inventory_independently(&manifest, &root)
            .unwrap_err()
            .contains("mismatch"));
        let (root2, mut manifest2) = fixture();
        manifest2["files"][0]["size_bytes"] = json!(999);
        assert!(verify_e14_inventory_independently(&manifest2, &root2)
            .unwrap_err()
            .contains("mismatch"));
        fs::remove_dir_all(root.parent().unwrap().parent().unwrap()).unwrap();
        fs::remove_dir_all(root2.parent().unwrap().parent().unwrap()).unwrap();
    }

    #[test]
    fn rejects_missing_extra_duplicate_and_unsorted_paths() {
        let (root, mut manifest) = fixture();
        manifest["files"].as_array_mut().unwrap().pop();
        assert!(verify_e14_inventory_independently(&manifest, &root).is_err());
        let (root2, mut manifest2) = fixture();
        manifest2["files"]
            .as_array_mut()
            .unwrap()
            .push(json!({"path":"Ghost.lean","size_bytes":1,"sha256":digest(b"x")}));
        assert!(verify_e14_inventory_independently(&manifest2, &root2).is_err());
        let (root3, mut manifest3) = fixture();
        let duplicate = manifest3["files"][0].clone();
        manifest3["files"]
            .as_array_mut()
            .unwrap()
            .insert(1, duplicate);
        assert!(verify_e14_inventory_independently(&manifest3, &root3).is_err());
        let (root4, mut manifest4) = fixture();
        manifest4["files"].as_array_mut().unwrap().reverse();
        assert!(verify_e14_inventory_independently(&manifest4, &root4).is_err());
        for root in [root, root2, root3, root4] {
            fs::remove_dir_all(root.parent().unwrap().parent().unwrap()).unwrap();
        }
    }

    #[test]
    fn verifies_committed_blobs_even_when_worktree_is_dirty() {
        let (root, manifest) = fixture();
        fs::write(root.join("A.lean"), "uncommitted working-tree change\\n").unwrap();
        assert_eq!(
            verify_e14_inventory_independently(&manifest, &root).unwrap(),
            2
        );
        fs::remove_dir_all(root.parent().unwrap().parent().unwrap()).unwrap();
    }

    #[test]
    fn rejects_wrong_commit_and_malformed_manifest() {
        let (root, mut manifest) = fixture();
        manifest["source_commit"] = json!("not-a-commit");
        assert!(verify_e14_inventory_independently(&manifest, &root).is_err());
        manifest["schema"] = json!("wrong");
        assert!(verify_e14_inventory_independently(&manifest, &root).is_err());
        fs::remove_dir_all(root.parent().unwrap().parent().unwrap()).unwrap();
    }
}
