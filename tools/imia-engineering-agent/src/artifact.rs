//! Independent local artifact byte verification for evidence references.
use sha2::{Digest, Sha256};
use std::fs::File;
use std::io::{self, Read};
use std::path::{Component, Path, PathBuf};

fn digest_file(path: &Path) -> Result<(String, u64), String> {
    let mut file = File::open(path).map_err(|e| format!("cannot open artifact: {e}"))?;
    let metadata = file
        .metadata()
        .map_err(|e| format!("cannot stat artifact: {e}"))?;
    if !metadata.is_file() {
        return Err("artifact must be a regular file".into());
    }
    let mut hasher = Sha256::new();
    let mut total = 0u64;
    let mut buffer = [0u8; 64 * 1024];
    loop {
        let count = file
            .read(&mut buffer)
            .map_err(|e| format!("artifact read failed: {e}"))?;
        if count == 0 {
            break;
        }
        hasher.update(&buffer[..count]);
        total = total
            .checked_add(count as u64)
            .ok_or("artifact size overflow")?;
    }
    Ok((format!("{:x}", hasher.finalize()), total))
}

/// Verify exact bytes of a repository-contained artifact against a lowercase SHA-256.
/// Symlinks are resolved before containment checking; paths outside the checkout fail closed.
pub fn verify_artifact(
    root: &Path,
    relative: &str,
    expected_sha256: &str,
) -> Result<String, String> {
    if relative.trim().is_empty() || Path::new(relative).is_absolute() {
        return Err("artifact path must be a nonempty repository-relative path".into());
    }
    if Path::new(relative).components().any(|c| {
        matches!(
            c,
            Component::ParentDir | Component::RootDir | Component::Prefix(_)
        )
    }) {
        return Err("artifact path traversal is not permitted".into());
    }
    if expected_sha256.len() != 64
        || !expected_sha256
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err("expected digest must be 64 lowercase hexadecimal SHA-256 characters".into());
    }
    let canonical_root = root
        .canonicalize()
        .map_err(|e| format!("cannot resolve repository root: {e}"))?;
    let candidate: PathBuf = canonical_root.join(relative);
    let canonical_file = candidate
        .canonicalize()
        .map_err(|e| format!("cannot resolve artifact: {e}"))?;
    if !canonical_file.starts_with(&canonical_root) {
        return Err("artifact resolves outside repository root".into());
    }
    let (actual, bytes) = digest_file(&canonical_file)?;
    if actual != expected_sha256 {
        return Err(format!(
            "artifact digest mismatch: expected {expected_sha256}, actual {actual}"
        ));
    }
    let display_path = canonical_file
        .strip_prefix(&canonical_root)
        .map_err(|_| "artifact containment failure")?
        .to_string_lossy();
    Ok(serde_json::json!({
        "schema": "imia.artifact-byte-verification.v1",
        "status": "BYTES_VERIFIED",
        "path": display_path,
        "sha256": actual,
        "bytes": bytes,
        "verification_scope": "local file bytes only",
        "limitations": [
            "Does not authenticate the artifact producer or source host.",
            "Does not establish experiment validity, operator independence, or scientific truth.",
            "The file may change after verification; callers must bind this result to an immutable artifact store or reverify before use."
        ]
    }).to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verifies_exact_file_bytes() {
        let root = std::env::temp_dir().join(format!("imia-artifact-{}", std::process::id()));
        std::fs::create_dir_all(&root).unwrap();
        std::fs::write(root.join("result.bin"), b"evidence").unwrap();
        let expected = format!("{:x}", Sha256::digest(b"evidence"));
        let report = verify_artifact(&root, "result.bin", &expected).unwrap();
        assert!(report.contains("BYTES_VERIFIED"));
        assert!(report.contains("\"bytes\":8"));
        std::fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn rejects_mismatch_and_traversal() {
        let root =
            std::env::temp_dir().join(format!("imia-artifact-negative-{}", std::process::id()));
        std::fs::create_dir_all(&root).unwrap();
        std::fs::write(root.join("result.bin"), b"evidence").unwrap();
        assert!(verify_artifact(&root, "result.bin", &"0".repeat(64))
            .unwrap_err()
            .contains("digest mismatch"));
        assert!(verify_artifact(&root, "../outside", &"0".repeat(64))
            .unwrap_err()
            .contains("traversal"));
        std::fs::remove_dir_all(root).unwrap();
    }
}
