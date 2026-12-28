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
        .ok_or_else(|| format!("source_range.{key}.line must be a non-negative integer"))?;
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
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 0, "column": 0}, "end": {"line": 1, "column": 0}, "selection_start": {"line": 0, "column": 0}, "selection_end": {"line": 0, "column": 1} },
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
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 0, "column": 0}, "end": {"line": 1, "column": 0}, "selection_start": {"line": 0, "column": 0}, "selection_end": {"line": 0, "column": 1} },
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
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 0, "column": 0}, "end": {"line": 1, "column": 0}, "selection_start": {"line": 0, "column": 0}, "selection_end": {"line": 0, "column": 1} },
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
            "module": "IMIA.Assurance.E14DependencyAuditFixture",
            "source_range": { "start": {"line": 0, "column": 0}, "end": {"line": 1, "column": 0}, "selection_start": {"line": 0, "column": 0}, "selection_end": {"line": 0, "column": 1} },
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
            "module": "IMIA.Assurance.NotInventoried",
            "source_range": { "start": {"line": 0, "column": 0}, "end": {"line": 1, "column": 0}, "selection_start": {"line": 0, "column": 0}, "selection_end": {"line": 0, "column": 1} },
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
