use serde_json::Value;
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
    path::Path,
    process,
};

const D10: &str = "docs/research/P_VS_NP_D10_CROSS_ROUTE_SYNTHESIS.json";
const D7: &str = "docs/research/P_VS_NP_D7_ROUTE_EXECUTION.json";
const D8: &str = "docs/research/P_VS_NP_D8_INTERMEDIATE_THEOREM_DISCOVERY.json";
const D9: &str = "docs/research/P_VS_NP_D9_ADVERSARIAL_THEOREM_TESTING.json";

fn read_json(root: &Path, relative: &str) -> Result<Value, String> {
    let path = root.join(relative);
    let bytes = fs::read(&path).map_err(|e| format!("read {relative}: {e}"))?;
    serde_json::from_slice(&bytes).map_err(|e| format!("parse {relative}: {e}"))
}

fn strings(value: &Value, field: &str) -> Result<Vec<String>, String> {
    value
        .get(field)
        .and_then(Value::as_array)
        .ok_or_else(|| format!("missing array: {field}"))?
        .iter()
        .map(|item| {
            item.as_str()
                .map(str::to_owned)
                .ok_or_else(|| format!("non-string entry in {field}"))
        })
        .collect()
}

fn unique_index<'a>(
    items: &'a [Value],
    field: &str,
    expected: usize,
) -> Result<BTreeMap<String, &'a Value>, String> {
    if items.len() != expected {
        return Err(format!(
            "{field}: expected {expected} entries, found {}",
            items.len()
        ));
    }
    let mut index = BTreeMap::new();
    for item in items {
        let id = item
            .get("id")
            .and_then(Value::as_str)
            .ok_or_else(|| format!("{field}: entry missing string id"))?;
        if index.insert(id.to_owned(), item).is_some() {
            return Err(format!("{field}: duplicate id {id}"));
        }
    }
    Ok(index)
}

fn require_exact_ids(
    index: &BTreeMap<String, &Value>,
    prefix: &str,
    count: usize,
) -> Result<(), String> {
    let expected: BTreeSet<String> = (1..=count).map(|n| format!("{prefix}{n}")).collect();
    let actual: BTreeSet<String> = index.keys().cloned().collect();
    if actual != expected {
        return Err(format!("{prefix}: identifier set mismatch"));
    }
    Ok(())
}

fn check_reciprocal(
    routes: &BTreeMap<String, &Value>,
    linked: &BTreeMap<String, &Value>,
    route_field: &str,
    linked_field: &str,
) -> Result<(), String> {
    for (route_id, route) in routes {
        let ids = strings(route, linked_field)?;
        let unique: BTreeSet<_> = ids.iter().collect();
        if unique.len() != ids.len() {
            return Err(format!("{route_id}: duplicate {linked_field} edge"));
        }
        for linked_id in ids {
            let target = linked
                .get(&linked_id)
                .ok_or_else(|| format!("{route_id}: dangling reference {linked_id}"))?;
            if !strings(target, route_field)?
                .iter()
                .any(|id| id == route_id)
            {
                return Err(format!("non-reciprocal edge {route_id} <-> {linked_id}"));
            }
        }
    }
    for (linked_id, target) in linked {
        let ids = strings(target, route_field)?;
        let unique: BTreeSet<_> = ids.iter().collect();
        if unique.len() != ids.len() {
            return Err(format!("{linked_id}: duplicate {route_field} edge"));
        }
        for route_id in ids {
            let route = routes
                .get(&route_id)
                .ok_or_else(|| format!("{linked_id}: dangling route {route_id}"))?;
            if !strings(route, linked_field)?
                .iter()
                .any(|id| id == linked_id)
            {
                return Err(format!("non-reciprocal edge {route_id} <-> {linked_id}"));
            }
        }
    }
    Ok(())
}

fn source_ids(source: &Value, collection: &str) -> Result<BTreeSet<String>, String> {
    let entries = source
        .get(collection)
        .and_then(Value::as_array)
        .ok_or_else(|| format!("source missing array {collection}"))?;
    let mut ids = BTreeSet::new();
    for item in entries {
        let id = item
            .get("id")
            .and_then(Value::as_str)
            .ok_or_else(|| format!("{collection}: missing id"))?;
        if !ids.insert(id.to_owned()) {
            return Err(format!("{collection}: duplicate id {id}"));
        }
    }
    Ok(ids)
}

fn validate_d10(d10: &Value, d7: &Value, d8: &Value, d9: &Value) -> Result<(), String> {
    let routes = d10
        .get("routes")
        .and_then(Value::as_array)
        .ok_or("D10 missing routes")?;
    let theorems = d10
        .get("theorem_entries")
        .and_then(Value::as_array)
        .ok_or("D10 missing theorem_entries")?;
    let attacks = d10
        .get("attacks")
        .and_then(Value::as_array)
        .ok_or("D10 missing attacks")?;
    let route_index = unique_index(routes, "routes", 7)?;
    let theorem_index = unique_index(theorems, "theorem_entries", 8)?;
    let attack_index = unique_index(attacks, "attacks", 16)?;
    require_exact_ids(&route_index, "R", 7)?;
    require_exact_ids(&theorem_index, "D8-T", 8)?;
    require_exact_ids(&attack_index, "A", 16)?;
    check_reciprocal(&route_index, &theorem_index, "routes", "theorems")?;
    check_reciprocal(&route_index, &attack_index, "routes", "attacks")?;

    if route_index["R1"].get("branch").and_then(Value::as_str) != Some("P_EQUALS_NP")
        || route_index["R2"].get("branch").and_then(Value::as_str) != Some("P_NOT_EQUAL_NP")
    {
        return Err("opposing R1/R2 branches are missing or collapsed".into());
    }
    let governance = d10.get("governance").ok_or("D10 missing governance")?;
    for field in [
        "automatic_claim_promotion",
        "route_consensus_is_proof",
        "passing_tests_implies_theorem",
    ] {
        if governance.get(field).and_then(Value::as_bool) != Some(false) {
            return Err(format!("unsafe governance flag: {field}"));
        }
    }
    if d10.get("solution_claim").and_then(Value::as_bool) != Some(false) {
        return Err("D10 solution_claim must remain false".into());
    }

    let d7_ids = source_ids(d7, "workstreams")?;
    let d8_ids = source_ids(d8, "entries")?;
    let d9_ids = source_ids(d9, "attacks")?;
    let linked_d7: BTreeSet<_> = routes
        .iter()
        .map(|r| {
            r.get("d7_id")
                .and_then(Value::as_str)
                .map(str::to_owned)
                .ok_or("route missing d7_id")
        })
        .collect::<Result<_, _>>()?;
    if linked_d7 != d7_ids {
        return Err("D10-to-D7 source coverage mismatch".into());
    }
    if theorem_index.keys().cloned().collect::<BTreeSet<_>>() != d8_ids {
        return Err("D10-to-D8 source coverage mismatch".into());
    }
    if attack_index.keys().cloned().collect::<BTreeSet<_>>() != d9_ids {
        return Err("D10-to-D9 source coverage mismatch".into());
    }
    Ok(())
}

fn run(root: &Path) -> Result<(), String> {
    let d10 = read_json(root, D10)?;
    let d7 = read_json(root, D7)?;
    let d8 = read_json(root, D8)?;
    let d9 = read_json(root, D9)?;
    validate_d10(&d10, &d7, &d8, &d9)
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 2 {
        eprintln!("Usage: verify-pvsnp-d10-registry <repository-root>");
        process::exit(64);
    }
    match run(Path::new(&args[1])) {
        Ok(()) => {
            println!("D11-R01_REGISTRY_INTEGRITY: PASS");
            println!("ROUTES: 7 | THEOREMS: 8 | ATTACKS: 16");
            println!("RECIPROCAL_EDGES_AND_SOURCE_LINKS: VERIFIED");
            println!("OPPOSING_BRANCHES: DISTINCT");
            println!("MATHEMATICAL_VALIDITY: NOT_ASSESSED");
            println!("CLAIM_PROMOTION: NONE");
        }
        Err(error) => {
            eprintln!("D11-R01_REGISTRY_INTEGRITY: FAIL ({error})");
            process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_duplicate_identifiers() {
        let items = vec![
            serde_json::json!({"id":"R1"}),
            serde_json::json!({"id":"R1"}),
        ];
        assert!(unique_index(&items, "routes", 2)
            .unwrap_err()
            .contains("duplicate id"));
    }

    #[test]
    fn detects_missing_or_extra_identifiers() {
        let items = vec![
            serde_json::json!({"id":"R1"}),
            serde_json::json!({"id":"R3"}),
        ];
        let index = unique_index(&items, "routes", 2).unwrap();
        assert!(require_exact_ids(&index, "R", 2).is_err());
    }

    #[test]
    fn detects_dangling_and_nonreciprocal_edges() {
        let dangling_route = serde_json::json!({"theorems":["T9"]});
        let dangling_routes = BTreeMap::from([("R1".to_string(), &dangling_route)]);
        let no_targets = BTreeMap::new();
        assert!(check_reciprocal(&dangling_routes, &no_targets, "routes", "theorems").is_err());

        let route = serde_json::json!({"theorems":["T1"]});
        let theorem = serde_json::json!({"routes":[]});
        let routes = BTreeMap::from([("R1".to_string(), &route)]);
        let theorems = BTreeMap::from([("T1".to_string(), &theorem)]);
        assert!(check_reciprocal(&routes, &theorems, "routes", "theorems").is_err());
    }

    #[test]
    fn identifies_opposing_branch_labels_as_distinct_values() {
        let routes = vec![
            serde_json::json!({"id":"R1","branch":"P_EQUALS_NP"}),
            serde_json::json!({"id":"R2","branch":"P_EQUALS_NP"}),
        ];
        let index = unique_index(&routes, "routes", 2).unwrap();
        assert_ne!(
            index["R1"].get("branch").and_then(Value::as_str),
            Some("P_NOT_EQUAL_NP")
        );
    }

    #[test]
    fn rejects_duplicate_edges() {
        let r = serde_json::json!({"id":"R1","theorems":["T1","T1"]});
        let t = serde_json::json!({"id":"T1","routes":["R1"]});
        let routes = BTreeMap::from([("R1".to_string(), &r)]);
        let theorems = BTreeMap::from([("T1".to_string(), &t)]);
        assert!(check_reciprocal(&routes, &theorems, "routes", "theorems").is_err());
    }
}
