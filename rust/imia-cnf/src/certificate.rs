//! Strict JSON interchange and source-binding for tree-decomposition certificates.
//!
//! The generator is untrusted. This module reconstructs CNF graphs from the
//! supplied DIMACS bytes, checks the canonical graph digest, and delegates the
//! mathematical decomposition checks to the independent in-memory verifier.
//! Acceptance establishes only a treewidth upper bound.

use crate::{
    build_cnf_graphs, parse_dimacs, verify_tree_decomposition, SimpleGraph, TreeDecomposition,
};
use serde::Deserialize;
use sha2::{Digest, Sha256};

const FORMAT: &str = "imia-tree-decomposition-v1";

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Certificate {
    format: String,
    graph: GraphRecord,
    decomposition: DecompositionRecord,
    provenance: Option<serde_json::Value>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct GraphRecord {
    kind: String,
    vertex_count: usize,
    adjacency: Vec<Vec<usize>>,
    source_dimacs_sha256: Option<String>,
    graph_sha256: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct DecompositionRecord {
    bags: Vec<Vec<usize>>,
    tree_edges: Vec<[usize; 2]>,
    width: usize,
}

/// Successful verification details. Width is a certified upper bound.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VerifiedCertificate {
    pub graph_kind: String,
    pub vertex_count: usize,
    pub edge_count: usize,
    pub width: usize,
    pub graph_sha256: String,
    pub source_dimacs_sha256: Option<String>,
}

pub fn sha256_hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

/// Canonical graph text defined by certificate format v1.
pub fn canonical_graph_bytes(graph: &SimpleGraph) -> Vec<u8> {
    let mut text = format!("IMIA-GRAPH-V1\n{}\n", graph.vertex_count());
    for (index, neighbors) in graph.adjacency.iter().enumerate() {
        for (position, neighbor) in neighbors.iter().enumerate() {
            if position > 0 {
                text.push(',');
            }
            text.push_str(&neighbor.to_string());
        }
        if index + 1 < graph.vertex_count() {
            text.push('\n');
        }
    }
    text.into_bytes()
}

pub fn graph_sha256(graph: &SimpleGraph) -> String {
    sha256_hex(&canonical_graph_bytes(graph))
}

fn graph_from_kind(kind: &str, dimacs: &[u8]) -> Result<SimpleGraph, String> {
    let input =
        std::str::from_utf8(dimacs).map_err(|e| format!("DIMACS input is not UTF-8: {e}"))?;
    let formula = parse_dimacs(input).map_err(|e| e.to_string())?;
    let graphs = build_cnf_graphs(&formula)?;
    match kind {
        "primal" => Ok(graphs.primal),
        "dual" => Ok(graphs.dual),
        "incidence" => Ok(graphs.incidence),
        "custom" => Err("custom graphs must use the custom-graph API".into()),
        other => Err(format!("unsupported graph kind: {other}")),
    }
}

/// Verify a CNF-derived v1 JSON certificate against exact DIMACS input bytes.
/// The certificate graph is an assertion to compare, never the authoritative graph.
pub fn verify_cnf_certificate_json(
    json: &str,
    dimacs_bytes: &[u8],
) -> Result<VerifiedCertificate, String> {
    let certificate: Certificate =
        serde_json::from_str(json).map_err(|e| format!("invalid certificate JSON: {e}"))?;
    if certificate.format != FORMAT {
        return Err(format!(
            "unsupported certificate format: {}",
            certificate.format
        ));
    }
    let expected = graph_from_kind(&certificate.graph.kind, dimacs_bytes)?;
    verify_against_graph(certificate, &expected, Some(dimacs_bytes))
}

/// Verify a v1 custom-graph certificate against a separately authenticated graph.
pub fn verify_custom_graph_certificate_json(
    json: &str,
    expected_graph: &SimpleGraph,
) -> Result<VerifiedCertificate, String> {
    let certificate: Certificate =
        serde_json::from_str(json).map_err(|e| format!("invalid certificate JSON: {e}"))?;
    if certificate.format != FORMAT {
        return Err(format!(
            "unsupported certificate format: {}",
            certificate.format
        ));
    }
    if certificate.graph.kind != "custom" {
        return Err("custom-graph API requires graph.kind = custom".into());
    }
    verify_against_graph(certificate, expected_graph, None)
}

fn verify_against_graph(
    certificate: Certificate,
    expected: &SimpleGraph,
    dimacs: Option<&[u8]>,
) -> Result<VerifiedCertificate, String> {
    let record = &certificate.graph;
    if record.vertex_count != record.adjacency.len() {
        return Err("graph.vertex_count does not match adjacency length".into());
    }
    if record.adjacency != expected.adjacency {
        return Err(
            "certificate graph adjacency does not match independently reconstructed graph".into(),
        );
    }
    if record.vertex_count != expected.vertex_count() {
        return Err("certificate graph vertex count does not match reconstructed graph".into());
    }
    let digest = graph_sha256(expected);
    if record.graph_sha256 != digest {
        return Err("graph_sha256 does not match canonical reconstructed graph".into());
    }
    let source_digest = dimacs.map(sha256_hex);
    if let Some(declared) = &record.source_dimacs_sha256 {
        if declared.len() != 64
            || !declared
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        {
            return Err("source_dimacs_sha256 must be 64 lowercase hexadecimal characters".into());
        }
        if source_digest.as_deref() != Some(declared.as_str()) {
            return Err("source_dimacs_sha256 does not match exact DIMACS input bytes".into());
        }
    }
    if matches!(record.kind.as_str(), "primal" | "dual" | "incidence") && dimacs.is_none() {
        return Err("CNF graph certificates require DIMACS source bytes".into());
    }
    let graph_kind = record.kind.clone();
    let decomposition = TreeDecomposition {
        bags: certificate.decomposition.bags,
        tree_edges: certificate
            .decomposition
            .tree_edges
            .into_iter()
            .map(|[a, b]| (a, b))
            .collect(),
    };
    let width = verify_tree_decomposition(expected, &decomposition)?;
    if certificate.decomposition.width != width {
        return Err(format!(
            "declared width {} does not match computed width {width}",
            certificate.decomposition.width
        ));
    }
    let _untrusted_provenance = certificate.provenance;
    Ok(VerifiedCertificate {
        graph_kind,
        vertex_count: expected.vertex_count(),
        edge_count: expected.edge_count(),
        width,
        graph_sha256: digest,
        source_dimacs_sha256: source_digest,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const DIMACS: &[u8] = b"p cnf 3 2\n1 2 0\n-2 3 0\n";

    fn valid() -> String {
        let graph = graph_from_kind("primal", DIMACS).unwrap();
        format!(
            r#"{{
          "format":"{FORMAT}",
          "graph":{{"kind":"primal","vertex_count":3,"adjacency":[[1],[0,2],[1]],"source_dimacs_sha256":"{}","graph_sha256":"{}"}},
          "decomposition":{{"bags":[[0,1],[1,2]],"tree_edges":[[0,1]],"width":1}},
          "provenance":{{"tool":"test"}}
        }}"#,
            sha256_hex(DIMACS),
            graph_sha256(&graph)
        )
    }

    #[test]
    fn accepts_valid_source_bound_certificate() {
        let result = verify_cnf_certificate_json(&valid(), DIMACS).unwrap();
        assert_eq!(
            (result.vertex_count, result.edge_count, result.width),
            (3, 2, 1)
        );
        assert_eq!(result.source_dimacs_sha256, Some(sha256_hex(DIMACS)));
    }

    #[test]
    fn rejects_changed_source() {
        // The added DIMACS comment preserves the graph while changing the exact source bytes.
        let changed = b"c changed source bytes\np cnf 3 2\n1 2 0\n-2 3 0\n";
        assert!(verify_cnf_certificate_json(&valid(), changed)
            .unwrap_err()
            .contains("source_dimacs_sha256"));
    }

    #[test]
    fn rejects_graph_and_digest_tampering() {
        let bad_graph = valid().replace("[[1],[0,2],[1]]", "[[1],[0],[1]]");
        assert!(verify_cnf_certificate_json(&bad_graph, DIMACS)
            .unwrap_err()
            .contains("adjacency"));
        let bad_hash = valid().replace(
            &graph_sha256(&graph_from_kind("primal", DIMACS).unwrap()),
            &"0".repeat(64),
        );
        assert!(verify_cnf_certificate_json(&bad_hash, DIMACS)
            .unwrap_err()
            .contains("graph_sha256"));
    }

    #[test]
    fn rejects_unknown_fields_versions_and_width_lies() {
        let unknown = valid().replace(
            r#""format":"imia-tree-decomposition-v1""#,
            r#""format":"imia-tree-decomposition-v1","extra":true"#,
        );
        assert!(verify_cnf_certificate_json(&unknown, DIMACS).is_err());
        let version = valid().replace(FORMAT, "imia-tree-decomposition-v2");
        assert!(verify_cnf_certificate_json(&version, DIMACS)
            .unwrap_err()
            .contains("unsupported certificate format"));
        let width = valid().replace(r#""width":1"#, r#""width":2"#);
        assert!(verify_cnf_certificate_json(&width, DIMACS)
            .unwrap_err()
            .contains("does not match computed width"));
    }

    #[test]
    fn rejects_invalid_decomposition_and_json() {
        let invalid = valid()
            .replace(r#""bags":[[0,1],[1,2]]"#, r#""bags":[[0],[1],[2]]"#)
            .replace(r#""tree_edges":[[0,1]]"#, r#""tree_edges":[[0,1],[1,2]]"#);
        assert!(verify_cnf_certificate_json(&invalid, DIMACS).is_err());
        assert!(verify_cnf_certificate_json("{", DIMACS).is_err());
    }

    #[test]
    fn canonical_empty_graph_has_no_trailing_newline() {
        assert_eq!(
            canonical_graph_bytes(&SimpleGraph { adjacency: vec![] }),
            b"IMIA-GRAPH-V1\n0"
        );
    }
}
