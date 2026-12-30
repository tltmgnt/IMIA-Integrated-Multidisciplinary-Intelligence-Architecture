//! Fail-closed validation for Lean E14 dependency-closure exporter records.
//! A valid record is structured evidence, not a proof of theorem correctness.
use serde_json::Value;
use std::collections::BTreeSet;

pub const E14_SCHEMA: &str = "imia.lean.dependency-closure.v2";

fn nonempty<'a>(value: &'a Value, key: &str) -> Result<&'a str, String> {
    value
        .get(key)
        .and_then(Value::as_str)
        .filter(|s| !s.trim().is_empty())
        .ok_or_else(|| format!("{key} must be a non-empty string"))
}

fn bool_field(value: &Value, key: &str) -> Result<bool, String> {
    value
        .get(key)
        .and_then(Value::as_bool)
        .ok_or_else(|| format!("{key} must be a boolean"))
}

fn names(value: &Value, key: &str) -> Result<Vec<String>, String> {
    let items = value
        .get(key)
        .and_then(Value::as_array)
        .ok_or_else(|| format!("{key} must be an array"))?;
    let mut unique = BTreeSet::new();
    let mut out = Vec::with_capacity(items.len());
    for item in items {
        let name = item
            .as_str()
            .filter(|s| !s.trim().is_empty())
            .ok_or_else(|| format!("{key} entries must be non-empty strings"))?;
        if !unique.insert(name.to_owned()) {
            return Err(format!("{key} contains duplicate declaration: {name}"));
        }
        out.push(name.to_owned());
    }
    Ok(out)
}

fn source_position(value: &Value, key: &str) -> Result<(u64, u64), String> {
    let position = value
        .get(key)
        .and_then(Value::as_object)
        .ok_or_else(|| format!("source_range.{key} must be an object"))?;
    let line = position
        .get("line")
        .and_then(Value::as_u64)
        .ok_or_else(|| format!("source_range.{key}.line must be a positive integer"))?;
    if line == 0 {
        return Err(format!("source_range.{key}.line must be 1-based"));
    }
    let column = position
        .get("column")
        .and_then(Value::as_u64)
        .ok_or_else(|| format!("source_range.{key}.column must be a non-negative integer"))?;
    Ok((line, column))
}

fn validate_source_range(record: &Value) -> Result<(), String> {
    let range = record
        .get("source_range")
        .and_then(Value::as_object)
        .ok_or("source_range must be an object")?;
    let start = source_position(&Value::Object(range.clone()), "start")?;
    let end = source_position(&Value::Object(range.clone()), "end")?;
    let selection_start = source_position(&Value::Object(range.clone()), "selection_start")?;
    let selection_end = source_position(&Value::Object(range.clone()), "selection_end")?;
    if start > end
        || selection_start > selection_end
        || selection_start < start
        || selection_end > end
    {
        return Err("source_range positions are inconsistent or out of order".into());
    }
    Ok(())
}

/// Validate one JSON object emitted by the Lean #imia_deps command.
pub fn validate_e14_dependency_record(record: &Value) -> Result<(), String> {
    if nonempty(record, "schema")? != E14_SCHEMA {
        return Err("unsupported E14 dependency record schema".into());
    }
    let root = nonempty(record, "declaration")?;
    nonempty(record, "type")?;
    let module = nonempty(record, "module")?;
    if module
        .split('.')
        .any(|part| part.is_empty() || !part.chars().all(|c| c.is_ascii_alphanumeric() || c == '_'))
    {
        return Err("module must be a valid dotted Lean module name".into());
    }
    validate_source_range(record)?;
    bool_field(record, "value_available")?;
    bool_field(record, "declaration_is_axiom")?;
    let direct = names(record, "dependencies")?;
    let closure = names(record, "transitive_dependencies")?;
    let axioms = names(record, "axioms")?;
    let unresolved = names(record, "unresolved_dependencies")?;

    if direct.iter().any(|name| name == root) || closure.iter().any(|name| name == root) {
        return Err("root declaration must not occur in its own dependency lists".into());
    }
    let closure_set: BTreeSet<&str> = closure.iter().map(String::as_str).collect();
    if let Some(missing) = direct
        .iter()
        .find(|name| !closure_set.contains(name.as_str()))
    {
        return Err(format!(
            "direct dependency missing from transitive closure: {missing}"
        ));
    }
    if let Some(outside) = axioms
        .iter()
        .find(|name| !closure_set.contains(name.as_str()))
    {
        return Err(format!(
            "axiom is not present in transitive closure: {outside}"
        ));
    }
    if !unresolved.is_empty() {
        return Err(format!(
            "dependency closure is incomplete; unresolved: {}",
            unresolved.join(", ")
        ));
    }
    Ok(())
}

/// Parse and validate every IMIA_DEPS record in a Lean log. Other log lines are ignored.
pub fn validate_e14_log(log: &str) -> Result<usize, String> {
    let mut count = 0usize;
    for (line_number, line) in log.lines().enumerate() {
        let Some(payload) = line.split_once("IMIA_DEPS ").map(|(_, p)| p) else {
            continue;
        };
        let record: Value = serde_json::from_str(payload).map_err(|error| {
            format!("line {}: invalid IMIA_DEPS JSON: {error}", line_number + 1)
        })?;
        validate_e14_dependency_record(&record)
            .map_err(|error| format!("line {}: {error}", line_number + 1))?;
        count += 1;
    }
    if count == 0 {
        return Err("no IMIA_DEPS records found".into());
    }
    Ok(count)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn valid() -> Value {
        json!({
            "schema": E14_SCHEMA,
            "declaration": "IMIA.Assurance.fixtureTheorem",
            "type": "True",
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 1, "column": 0}, "end": {"line": 2, "column": 0}, "selection_start": {"line": 1, "column": 0}, "selection_end": {"line": 1, "column": 1} },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": ["IMIA.Assurance.fixtureIntermediate"],
            "transitive_dependencies": [
                "IMIA.Assurance.fixtureIntermediate",
                "IMIA.Assurance.fixtureAxiom"
            ],
            "axioms": ["IMIA.Assurance.fixtureAxiom"],
            "unresolved_dependencies": []
        })
    }

    #[test]
    fn accepts_complete_transitive_axiom_record() {
        assert!(validate_e14_dependency_record(&valid()).is_ok());
    }

    #[test]
    fn rejects_missing_declaration_type() {
        let mut record = valid();
        record.as_object_mut().unwrap().remove("type");
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("type"));
    }

    #[test]
    fn rejects_empty_declaration_type() {
        let mut record = valid();
        record["type"] = json!("  ");
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("type"));
    }

    #[test]
    fn rejects_unresolved_dependency_even_if_closure_is_present() {
        let mut record = valid();
        record["unresolved_dependencies"] = json!(["IMIA.Missing.constant"]);
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("incomplete"));
    }

    #[test]
    fn rejects_direct_dependency_missing_from_closure() {
        let mut record = valid();
        record["transitive_dependencies"] = json!(["IMIA.Assurance.fixtureAxiom"]);
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("missing from transitive closure"));
    }

    #[test]
    fn rejects_axiom_not_in_closure() {
        let mut record = valid();
        record["axioms"] = json!(["IMIA.Assurance.unrelatedAxiom"]);
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("not present"));
    }

    #[test]
    fn rejects_duplicate_dependency_names() {
        let mut record = valid();
        record["dependencies"] = json!([
            "IMIA.Assurance.fixtureIntermediate",
            "IMIA.Assurance.fixtureIntermediate"
        ]);
        assert!(validate_e14_dependency_record(&record)
            .unwrap_err()
            .contains("duplicate"));
    }

    #[test]
    fn accepts_noncomputable_non_axiom_record() {
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "IMIA.Assurance.fixtureNoncomputable",
            "type": "True",
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 1, "column": 0}, "end": {"line": 2, "column": 0}, "selection_start": {"line": 1, "column": 0}, "selection_end": {"line": 1, "column": 1} },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        assert!(validate_e14_dependency_record(&record).is_ok());
    }

    #[test]
    fn rejects_log_without_export_records() {
        assert!(validate_e14_log("Lean build completed").is_err());
    }

    #[test]
    fn validates_multiple_records_in_log() {
        let a = valid();
        let b = json!({
            "schema": E14_SCHEMA,
            "declaration": "IMIA.Assurance.fixtureNoncomputable",
            "type": "True",
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 1, "column": 0}, "end": {"line": 2, "column": 0}, "selection_start": {"line": 1, "column": 0}, "selection_end": {"line": 1, "column": 1} },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}\ninfo: IMIA_DEPS {}", a, b);
        assert_eq!(validate_e14_log(&log).unwrap(), 2);
    }
}

/// Validate exporter records and bind every declaration's origin module to the
/// exact source-file entry in a previously verified E14 source inventory.
pub fn validate_e14_log_against_inventory(log: &str, inventory: &Value) -> Result<usize, String> {
    if inventory.get("schema").and_then(Value::as_str)
        != Some(crate::e14_source_inventory::SOURCE_INVENTORY_SCHEMA)
    {
        return Err("unsupported or missing E14 source inventory".into());
    }
    let files = inventory
        .get("files")
        .and_then(Value::as_array)
        .ok_or("source inventory files must be an array")?;
    let mut indexed = std::collections::BTreeMap::new();
    for file in files {
        let path = nonempty(file, "path")?;
        let digest = nonempty(file, "sha256")?;
        if digest.len() != 64
            || !digest
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        {
            return Err(format!("invalid source inventory SHA-256 for {path}"));
        }
        if indexed.insert(path.to_owned(), digest.to_owned()).is_some() {
            return Err(format!("duplicate source inventory path: {path}"));
        }
    }

    let mut count = 0usize;
    let mut declarations = BTreeSet::new();
    for (line_number, line) in log.lines().enumerate() {
        let Some(payload) = line.split_once("IMIA_DEPS ").map(|(_, p)| p) else {
            continue;
        };
        let record: Value = serde_json::from_str(payload).map_err(|error| {
            format!("line {}: invalid IMIA_DEPS JSON: {error}", line_number + 1)
        })?;
        validate_e14_dependency_record(&record)
            .map_err(|error| format!("line {}: {error}", line_number + 1))?;
        let declaration = nonempty(&record, "declaration")?;
        if !declarations.insert(declaration.to_owned()) {
            return Err(format!(
                "line {}: duplicate declaration record: {declaration}",
                line_number + 1
            ));
        }
        let module = nonempty(&record, "module")?;
        let source_path = format!("{}.lean", module.replace('.', "/"));
        if !indexed.contains_key(&source_path) {
            return Err(format!(
                "line {}: declaration {declaration} maps to {source_path}, absent from source inventory",
                line_number + 1
            ));
        }
        count += 1;
    }
    if count == 0 {
        return Err("no IMIA_DEPS records found".into());
    }
    Ok(count)
}

#[cfg(test)]
mod provenance_tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn binds_exported_declaration_to_inventory_file_and_digest() {
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "IMIA.Assurance.E14Fixture.fixtureTheorem",
            "type": "True",
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 1, "column": 0}, "end": {"line": 2, "column": 0}, "selection_start": {"line": 1, "column": 0}, "selection_end": {"line": 1, "column": 1} },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}", record);
        let inventory = json!({
            "schema": crate::e14_source_inventory::SOURCE_INVENTORY_SCHEMA,
            "source_commit": "a".repeat(40),
            "files": [{
                "path": "IMIA/Assurance/E14DependencyAuditFixture.lean",
                "size_bytes": 128,
                "sha256": "b".repeat(64)
            }]
        });
        assert_eq!(
            validate_e14_log_against_inventory(&log, &inventory).unwrap(),
            1
        );
    }

    #[test]
    fn rejects_module_absent_from_inventory() {
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "IMIA.Assurance.E14Fixture.fixtureTheorem",
            "type": "True",
            "module": "IMIA.Assurance.NotInventoried",
            "source_range": { "start": {"line": 1, "column": 0}, "end": {"line": 2, "column": 0}, "selection_start": {"line": 1, "column": 0}, "selection_end": {"line": 1, "column": 1} },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}", record);
        let inventory = json!({
            "schema": crate::e14_source_inventory::SOURCE_INVENTORY_SCHEMA,
            "source_commit": "a".repeat(40),
            "files": [{
                "path": "IMIA/Assurance/E14DependencyAuditFixture.lean",
                "size_bytes": 128,
                "sha256": "b".repeat(64)
            }]
        });
        assert!(validate_e14_log_against_inventory(&log, &inventory)
            .unwrap_err()
            .contains("absent from source inventory"));
    }
}

/// Convert Lean's 1-based line / 0-based Unicode-scalar column coordinates
/// into a UTF-8 byte offset. This mirrors FileMap.ofPosition's character
/// stepping without treating a character column as a byte index.
pub fn lean_position_to_byte_offset(source: &str, line: u64, column: u64) -> Result<usize, String> {
    if line == 0 {
        return Err("Lean source lines are 1-based".into());
    }
    let mut line_starts = vec![0usize];
    for (index, byte) in source.bytes().enumerate() {
        if byte == b'\n' {
            line_starts.push(index + 1);
        }
    }
    let line_index = usize::try_from(line - 1).map_err(|_| "line coordinate overflow")?;
    let start = *line_starts
        .get(line_index)
        .ok_or("line coordinate is outside source")?;
    // Lean's FileMap records the position immediately after each LF as the
    // next line's start. The LF itself belongs to neither line's columns.
    // A CR preceding LF remains a source character, matching String.next.
    let line_end = source[start..]
        .find('\n')
        .map(|offset| start + offset)
        .unwrap_or(source.len());
    let line_text = &source[start..line_end];
    let column_index = usize::try_from(column).map_err(|_| "column coordinate overflow")?;
    let relative = line_text
        .char_indices()
        .nth(column_index)
        .map(|(offset, _)| offset)
        .or_else(|| (line_text.chars().count() == column_index).then_some(line_text.len()))
        .ok_or("column coordinate is outside source line")?;
    Ok(start + relative)
}

/// Reconstruct a half-open source slice from a Lean-native range.
pub fn reconstruct_lean_source_slice(
    source: &str,
    start: (u64, u64),
    end: (u64, u64),
) -> Result<&str, String> {
    if start > end {
        return Err("source range start is after end".into());
    }
    let start_offset = lean_position_to_byte_offset(source, start.0, start.1)?;
    let end_offset = lean_position_to_byte_offset(source, end.0, end.1)?;
    source
        .get(start_offset..end_offset)
        .ok_or_else(|| "source range does not align to UTF-8 boundaries".into())
}

/// Read a manifest-relative source file without following symlinks.
///
/// On Unix, every path component is opened relative to an already-open
/// directory descriptor with O_NOFOLLOW. The final bytes are read from the
/// opened file descriptor, so a concurrent rename/symlink swap cannot redirect
/// the read after validation. The source root is the caller-supplied trust
/// anchor; symlinks used to resolve that root are intentionally outside this
/// relative-path guarantee.
#[cfg(unix)]
fn read_inventory_source_file(
    source_root: &std::path::Path,
    relative: &std::path::Path,
) -> Result<Vec<u8>, String> {
    use std::ffi::CString;
    use std::io::Read;
    use std::os::fd::{AsRawFd, FromRawFd};
    use std::os::unix::ffi::OsStrExt;

    let root =
        std::fs::File::open(source_root).map_err(|e| format!("cannot open source root: {e}"))?;
    if !root
        .metadata()
        .map_err(|e| format!("cannot inspect source root: {e}"))?
        .is_dir()
    {
        return Err("source root is not a directory".into());
    }

    let components: Vec<_> = relative.components().collect();
    if components.is_empty() {
        return Err("source inventory path is empty".into());
    }
    let mut directory = root;
    for (index, component) in components.iter().enumerate() {
        let std::path::Component::Normal(name) = component else {
            return Err("source inventory path contains a non-normal component".into());
        };
        let name = CString::new(name.as_bytes())
            .map_err(|_| "source inventory path contains a NUL byte".to_string())?;
        let final_component = index + 1 == components.len();
        let flags = if final_component {
            // O_NONBLOCK prevents a malicious FIFO substitution from hanging
            // the verifier before fstat rejects the non-regular file.
            libc::O_RDONLY | libc::O_CLOEXEC | libc::O_NOFOLLOW | libc::O_NONBLOCK
        } else {
            libc::O_RDONLY | libc::O_CLOEXEC | libc::O_NOFOLLOW | libc::O_DIRECTORY
        };
        // SAFETY: directory is a live descriptor; name is NUL-terminated;
        // openat returns a new owned descriptor or -1.
        let fd = unsafe { libc::openat(directory.as_raw_fd(), name.as_ptr(), flags) };
        if fd < 0 {
            let error = std::io::Error::last_os_error();
            return Err(format!("cannot safely open source path component: {error}"));
        }
        // SAFETY: fd is a newly-created descriptor owned by this File.
        let opened = unsafe { std::fs::File::from_raw_fd(fd) };
        let metadata = opened
            .metadata()
            .map_err(|e| format!("cannot inspect opened source component: {e}"))?;
        if final_component {
            if !metadata.is_file() {
                return Err("source path final component is not a regular file".into());
            }
            let mut bytes = Vec::new();
            let mut file = opened;
            file.read_to_end(&mut bytes)
                .map_err(|e| format!("cannot read opened source file: {e}"))?;
            return Ok(bytes);
        }
        if !metadata.is_dir() {
            return Err("source path intermediate component is not a directory".into());
        }
        directory = opened;
    }
    Err("source inventory path did not resolve to a file".into())
}

/// Non-Unix fallback retains deterministic symlink checks. It cannot provide
/// the same concurrent-mutation guarantee as descriptor-relative O_NOFOLLOW.
#[cfg(not(unix))]
fn read_inventory_source_file(
    source_root: &std::path::Path,
    relative: &std::path::Path,
) -> Result<Vec<u8>, String> {
    let root = std::fs::canonicalize(source_root)
        .map_err(|e| format!("cannot resolve source root: {e}"))?;
    let mut current = root.clone();
    let components: Vec<_> = relative.components().collect();
    for (index, component) in components.iter().enumerate() {
        let std::path::Component::Normal(name) = component else {
            return Err("source inventory path contains a non-normal component".into());
        };
        current.push(name);
        let metadata = std::fs::symlink_metadata(&current)
            .map_err(|e| format!("cannot inspect source path {}: {e}", current.display()))?;
        if metadata.file_type().is_symlink() {
            return Err(format!(
                "symlink component is not permitted: {}",
                current.display()
            ));
        }
        let is_last = index + 1 == components.len();
        if (!is_last && !metadata.is_dir()) || (is_last && !metadata.is_file()) {
            return Err(format!(
                "source path has an unexpected file type: {}",
                current.display()
            ));
        }
    }
    let resolved = std::fs::canonicalize(&current)
        .map_err(|e| format!("cannot resolve source file {}: {e}", current.display()))?;
    if !resolved.starts_with(&root) {
        return Err("resolved source path escapes source root".into());
    }
    std::fs::read(resolved).map_err(|e| format!("cannot read source file: {e}"))
}

/// Independently reconstruct declaration and selection slices from the
/// commit-bound source bytes. The caller must first validate the inventory
/// against the checked-out commit; this function additionally rechecks each
/// file's byte length and SHA-256 before using it.
pub fn validate_e14_source_slices(
    log: &str,
    inventory: &Value,
    source_root: &std::path::Path,
) -> Result<usize, String> {
    if inventory.get("schema").and_then(Value::as_str)
        != Some(crate::e14_source_inventory::SOURCE_INVENTORY_SCHEMA)
    {
        return Err("unsupported or missing E14 source inventory".into());
    }
    let files = inventory
        .get("files")
        .and_then(Value::as_array)
        .ok_or("source inventory files must be an array")?;
    let mut indexed = std::collections::BTreeMap::new();
    for file in files {
        let path = nonempty(file, "path")?;
        let relative = std::path::Path::new(path);
        if relative.is_absolute()
            || relative
                .components()
                .any(|c| !matches!(c, std::path::Component::Normal(_)))
            || !path.ends_with(".lean")
        {
            return Err(format!("unsafe source inventory path: {path}"));
        }
        let digest = nonempty(file, "sha256")?;
        let size = file
            .get("size_bytes")
            .and_then(Value::as_u64)
            .ok_or_else(|| format!("invalid size_bytes for {path}"))?;
        if digest.len() != 64
            || !digest
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        {
            return Err(format!("invalid source inventory SHA-256 for {path}"));
        }
        if indexed
            .insert(path.to_owned(), (digest.to_owned(), size))
            .is_some()
        {
            return Err(format!("duplicate source inventory path: {path}"));
        }
    }

    let mut count = 0usize;
    for (line_number, line) in log.lines().enumerate() {
        let Some(payload) = line.split_once("IMIA_DEPS ").map(|(_, p)| p) else {
            continue;
        };
        let record: Value = serde_json::from_str(payload)
            .map_err(|e| format!("line {}: invalid IMIA_DEPS JSON: {e}", line_number + 1))?;
        validate_e14_dependency_record(&record)
            .map_err(|e| format!("line {}: {e}", line_number + 1))?;
        let module = nonempty(&record, "module")?;
        let path = format!("{}.lean", module.replace('.', "/"));
        let (expected_digest, expected_size) = indexed.get(&path).ok_or_else(|| {
            format!(
                "line {}: source file absent from inventory: {path}",
                line_number + 1
            )
        })?;
        let bytes = read_inventory_source_file(source_root, std::path::Path::new(&path))
            .map_err(|e| format!("line {}: cannot safely read {path}: {e}", line_number + 1))?;
        if bytes.len() as u64 != *expected_size || crate::sha256_hex(&bytes) != *expected_digest {
            return Err(format!(
                "line {}: source bytes do not match inventory: {path}",
                line_number + 1
            ));
        }
        let source = std::str::from_utf8(&bytes)
            .map_err(|e| format!("line {}: source is not valid UTF-8: {e}", line_number + 1))?;
        let range = record.get("source_range").ok_or("missing source_range")?;
        let start = source_position(range, "start")?;
        let end = source_position(range, "end")?;
        let selection_start = source_position(range, "selection_start")?;
        let selection_end = source_position(range, "selection_end")?;
        let declaration_slice = reconstruct_lean_source_slice(source, start, end)
            .map_err(|e| format!("line {}: declaration range: {e}", line_number + 1))?;
        let selection_slice = reconstruct_lean_source_slice(source, selection_start, selection_end)
            .map_err(|e| format!("line {}: selection range: {e}", line_number + 1))?;
        if declaration_slice.trim().is_empty() || selection_slice.trim().is_empty() {
            return Err(format!(
                "line {}: reconstructed declaration or selection slice is empty",
                line_number + 1
            ));
        }
        count += 1;
    }
    if count == 0 {
        return Err("no IMIA_DEPS records found".into());
    }
    Ok(count)
}

#[cfg(test)]
mod source_slice_tests {
    use super::*;
    use serde_json::json;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn commit_fixture(root: &std::path::Path) -> String {
        fn git(root: &std::path::Path, args: &[&str]) -> std::process::Output {
            let output = std::process::Command::new("git")
                .arg("-C")
                .arg(root)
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
        git(root, &["init"]);
        git(
            root,
            &["config", "user.email", "imia-tests@example.invalid"],
        );
        git(root, &["config", "user.name", "IMIA Test"]);
        git(root, &["add", "."]);
        git(root, &["commit", "-m", "source slice fixture"]);
        String::from_utf8(git(root, &["rev-parse", "HEAD"]).stdout)
            .unwrap()
            .trim()
            .to_owned()
    }

    #[test]
    fn maps_unicode_scalar_columns_to_utf8_offsets() {
        let source = "αβx\nnext";
        assert_eq!(lean_position_to_byte_offset(source, 1, 0).unwrap(), 0);
        assert_eq!(lean_position_to_byte_offset(source, 1, 1).unwrap(), 2);
        assert_eq!(lean_position_to_byte_offset(source, 1, 2).unwrap(), 4);
        assert_eq!(lean_position_to_byte_offset(source, 2, 0).unwrap(), 6);
        assert_eq!(
            reconstruct_lean_source_slice(source, (1, 1), (1, 3)).unwrap(),
            "βx"
        );
    }

    #[test]
    fn handles_crlf_and_final_empty_line() {
        let source = "a\r\nb\n";
        assert_eq!(
            reconstruct_lean_source_slice(source, (1, 0), (1, 2)).unwrap(),
            "a\r"
        );
        assert_eq!(lean_position_to_byte_offset(source, 2, 0).unwrap(), 3);
        assert_eq!(lean_position_to_byte_offset(source, 3, 0).unwrap(), 5);
    }

    #[test]
    fn rejects_zero_lines_and_out_of_bounds_coordinates() {
        let source = "abc\n";
        assert!(lean_position_to_byte_offset(source, 0, 0).is_err());
        assert_eq!(lean_position_to_byte_offset(source, 1, 3).unwrap(), 3);
        assert!(lean_position_to_byte_offset(source, 1, 4).is_err());
        assert!(lean_position_to_byte_offset(source, 3, 0).is_err());
    }

    #[test]
    fn rejects_reversed_ranges() {
        assert!(reconstruct_lean_source_slice("abc", (1, 2), (1, 1)).is_err());
    }

    #[test]
    fn line_end_excludes_lf_but_preserves_crlf_carriage_return() {
        let source = "abc\nq";
        assert_eq!(lean_position_to_byte_offset(source, 1, 3).unwrap(), 3);
        assert!(lean_position_to_byte_offset(source, 1, 4).is_err());
        assert_eq!(
            reconstruct_lean_source_slice(source, (1, 0), (1, 3)).unwrap(),
            "abc"
        );

        let crlf = "a\r\nb";
        assert_eq!(
            reconstruct_lean_source_slice(crlf, (1, 0), (1, 2)).unwrap(),
            "a\r"
        );
        assert_eq!(lean_position_to_byte_offset(crlf, 2, 0).unwrap(), 3);
    }

    #[test]
    fn verifies_reconstructed_slices_against_inventoried_source_bytes() {
        let root = std::env::temp_dir().join(format!(
            "imia-e14-source-slice-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&root).unwrap();
        let source = "namespace Demo\ndef foo := 1\n";
        std::fs::write(root.join("Demo.lean"), source).unwrap();
        let commit = commit_fixture(&root);
        let inventory =
            crate::e14_source_inventory::build_source_inventory(&root, &commit).unwrap();
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "Demo.foo",
            "type": "True",
            "module": "Demo",
            "source_range": {
                "start": {"line": 2, "column": 0},
                "end": {"line": 2, "column": 12},
                "selection_start": {"line": 2, "column": 4},
                "selection_end": {"line": 2, "column": 7}
            },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}", record);
        assert_eq!(
            validate_e14_source_slices(&log, &inventory, &root).unwrap(),
            1
        );

        std::fs::write(root.join("Demo.lean"), "namespace Demo\ndef bar := 1\n").unwrap();
        assert!(validate_e14_source_slices(&log, &inventory, &root)
            .unwrap_err()
            .contains("source bytes do not match inventory"));
        std::fs::remove_dir_all(root).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn rejects_symlinked_inventory_source_file() {
        use std::os::unix::fs::symlink;

        let root = std::env::temp_dir().join(format!(
            "imia-e14-source-symlink-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let outside = root.with_extension("outside.lean");
        std::fs::create_dir_all(&root).unwrap();
        let source = "namespace Demo\ndef foo := 1\n";
        std::fs::write(root.join("Demo.lean"), source).unwrap();
        let commit = commit_fixture(&root);
        let inventory =
            crate::e14_source_inventory::build_source_inventory(&root, &commit).unwrap();
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "Demo.foo",
            "type": "True",
            "module": "Demo",
            "source_range": {
                "start": {"line": 2, "column": 0},
                "end": {"line": 2, "column": 12},
                "selection_start": {"line": 2, "column": 4},
                "selection_end": {"line": 2, "column": 7}
            },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}", record);
        std::fs::write(&outside, source).unwrap();
        std::fs::remove_file(root.join("Demo.lean")).unwrap();
        symlink(&outside, root.join("Demo.lean")).unwrap();

        let error = validate_e14_source_slices(&log, &inventory, &root).unwrap_err();
        assert!(
            error.contains("cannot safely open source path component"),
            "{error}"
        );

        std::fs::remove_file(root.join("Demo.lean")).unwrap();
        std::fs::remove_file(outside).unwrap();
        std::fs::remove_dir_all(root).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn rejects_symlinked_inventory_parent_directory() {
        use std::os::unix::fs::symlink;

        let root = std::env::temp_dir().join(format!(
            "imia-e14-parent-symlink-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let outside = root.with_extension("outside");
        std::fs::create_dir_all(root.join("Demo")).unwrap();
        std::fs::create_dir_all(outside.join("Demo")).unwrap();
        let source = "namespace Demo\nnamespace Sub\ndef foo := 1\n";
        std::fs::write(root.join("Demo/Sub.lean"), source).unwrap();
        let commit = commit_fixture(&root);
        let inventory =
            crate::e14_source_inventory::build_source_inventory(&root, &commit).unwrap();
        let record = json!({
            "schema": E14_SCHEMA,
            "declaration": "Demo.Sub.foo",
            "type": "True",
            "module": "Demo.Sub",
            "source_range": {
                "start": {"line": 3, "column": 0},
                "end": {"line": 3, "column": 12},
                "selection_start": {"line": 3, "column": 4},
                "selection_end": {"line": 3, "column": 7}
            },
            "value_available": true,
            "declaration_is_axiom": false,
            "dependencies": [],
            "transitive_dependencies": [],
            "axioms": [],
            "unresolved_dependencies": []
        });
        let log = format!("info: IMIA_DEPS {}", record);
        std::fs::write(outside.join("Demo/Sub.lean"), source).unwrap();
        std::fs::remove_dir_all(root.join("Demo")).unwrap();
        symlink(outside.join("Demo"), root.join("Demo")).unwrap();

        let error = validate_e14_source_slices(&log, &inventory, &root).unwrap_err();
        assert!(
            error.contains("cannot safely open source path component"),
            "{error}"
        );

        std::fs::remove_file(root.join("Demo")).unwrap();
        std::fs::remove_dir_all(root).unwrap();
        std::fs::remove_dir_all(outside).unwrap();
    }
    #[cfg(unix)]
    #[test]
    fn rejects_fifo_as_inventory_source_without_blocking() {
        use std::ffi::CString;
        use std::os::unix::ffi::OsStrExt;

        let root = std::env::temp_dir().join(format!(
            "imia-e14-fifo-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&root).unwrap();
        let fifo = root.join("source.lean");
        let fifo_c = CString::new(fifo.as_os_str().as_bytes()).unwrap();
        // SAFETY: fifo_c is NUL-terminated and points to a path under our
        // unique temporary directory; mkfifo creates the test fixture.
        let result = unsafe { libc::mkfifo(fifo_c.as_ptr(), 0o600) };
        assert_eq!(
            result,
            0,
            "mkfifo failed: {}",
            std::io::Error::last_os_error()
        );

        let error =
            read_inventory_source_file(&root, std::path::Path::new("source.lean")).unwrap_err();
        assert!(
            error.contains("final component is not a regular file"),
            "{error}"
        );

        std::fs::remove_file(&fifo).unwrap();
        std::fs::remove_dir_all(&root).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn concurrent_parent_symlink_swap_never_redirects_source_read() {
        use std::os::unix::fs::symlink;
        use std::sync::{
            atomic::{AtomicBool, Ordering},
            Arc,
        };

        let root = std::env::temp_dir().join(format!(
            "imia-e14-toctou-race-{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let outside = root.with_extension("outside");
        let held = root.with_extension("held");
        std::fs::create_dir_all(root.join("Demo")).unwrap();
        std::fs::create_dir_all(outside.join("Demo")).unwrap();
        std::fs::write(root.join("Demo/Sub.lean"), b"trusted source").unwrap();
        std::fs::write(outside.join("Demo/Sub.lean"), b"attacker source").unwrap();

        let running = Arc::new(AtomicBool::new(true));
        let attacker_running = Arc::clone(&running);
        let attacker_root = root.clone();
        let attacker_outside = outside.clone();
        let attacker_held = held.clone();
        let attacker = std::thread::spawn(move || {
            while attacker_running.load(Ordering::Relaxed) {
                if std::fs::rename(attacker_root.join("Demo"), &attacker_held).is_ok() {
                    if symlink(attacker_outside.join("Demo"), attacker_root.join("Demo")).is_ok() {
                        let _ = std::fs::remove_file(attacker_root.join("Demo"));
                    }
                    let _ = std::fs::rename(&attacker_held, attacker_root.join("Demo"));
                }
            }
        });

        for _ in 0..5_000 {
            if let Ok(bytes) =
                read_inventory_source_file(&root, std::path::Path::new("Demo/Sub.lean"))
            {
                assert_eq!(
                    bytes, b"trusted source",
                    "a concurrent symlink swap redirected the source read"
                );
            }
            // A missing or symlinked component must fail closed.
        }

        running.store(false, Ordering::Relaxed);
        attacker.join().unwrap();
        if held.exists() {
            let _ = std::fs::rename(&held, root.join("Demo"));
        }
        let _ = std::fs::remove_file(root.join("Demo"));
        std::fs::remove_dir_all(&root).unwrap();
        std::fs::remove_dir_all(&outside).unwrap();
    }
}
