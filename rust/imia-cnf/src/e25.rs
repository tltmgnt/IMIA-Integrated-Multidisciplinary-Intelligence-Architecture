//! E25 deterministic CNF instance generation and independently recomputable metrics.
//!
//! This module deliberately implements only the generator/evidence-input vertical
//! slice. It does not execute solvers, infer complexity classes, or validate UNSAT.

use crate::{parse_dimacs, Formula, Literal};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

pub const GENERATOR_VERSION: &str = "e25-generator-v1";
pub const MAX_VARIABLES: u32 = 100_000;
pub const MAX_CLAUSES: u32 = 1_000_000;
pub const MAX_LITERALS: u64 = 10_000_000;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "family", rename_all = "snake_case")]
pub enum GeneratorSpec {
    RandomKcnf {
        variables: u32,
        clauses: u32,
        width: u32,
        seed: u64,
    },
    PlantedKcnf {
        variables: u32,
        clauses: u32,
        width: u32,
        seed: u64,
    },
    GraphColoring {
        vertices: u32,
        colors: u32,
        extra_edges: u32,
        seed: u64,
    },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct FormulaMetrics {
    pub variable_count: u64,
    pub clause_count: u64,
    pub literal_count: u64,
    pub clause_width_histogram: Vec<WidthCount>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct WidthCount {
    pub width: u64,
    pub clauses: u64,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct GeneratorMetadata {
    pub version: String,
    pub family: String,
    pub parameters: BTreeMap<String, u64>,
    pub seed: u64,
    pub planted_assignment: Option<Vec<bool>>,
    pub sha256: String,
    pub byte_count: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GeneratedInstance {
    pub dimacs: Vec<u8>,
    pub formula: Formula,
    pub metrics: FormulaMetrics,
    pub metadata: GeneratorMetadata,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GenerationError(pub String);

impl std::fmt::Display for GenerationError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for GenerationError {}

/// Small specified PRNG: SplitMix64. Its algorithm is part of generator v1.
#[derive(Clone, Debug)]
struct SplitMix64(u64);
impl SplitMix64 {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn below(&mut self, upper: u32) -> u32 {
        // upper is validated nonzero. Modulo bias is acceptable and documented
        // as part of this deterministic experimental generator.
        (self.next() % u64::from(upper)) as u32
    }
    fn bit(&mut self) -> bool {
        self.next() & 1 == 1
    }
}

fn validate_kcnf(variables: u32, clauses: u32, width: u32) -> Result<(), GenerationError> {
    if variables == 0 || variables > MAX_VARIABLES {
        return Err(GenerationError(format!(
            "variables must be in 1..={MAX_VARIABLES}"
        )));
    }
    if clauses > MAX_CLAUSES {
        return Err(GenerationError(format!("clauses must be <= {MAX_CLAUSES}")));
    }
    if width == 0 || width > variables {
        return Err(GenerationError("width must be in 1..=variables".into()));
    }
    let literals = u64::from(clauses)
        .checked_mul(u64::from(width))
        .ok_or_else(|| GenerationError("literal count overflow".into()))?;
    if literals > MAX_LITERALS {
        return Err(GenerationError(format!(
            "literal count exceeds {MAX_LITERALS}"
        )));
    }
    Ok(())
}

fn literal(variable: u32, positive: bool) -> Literal {
    Literal {
        variable_index: (variable - 1) as usize,
        positive,
    }
}

fn dimacs_bytes(formula: &Formula) -> Result<Vec<u8>, GenerationError> {
    let mut out = format!(
        "p cnf {} {}\n",
        formula.variable_count,
        formula.clauses.len()
    );
    for clause in &formula.clauses {
        for lit in clause {
            let variable = lit
                .variable_index
                .checked_add(1)
                .ok_or_else(|| GenerationError("variable index overflow".into()))?;
            let signed = i64::try_from(variable)
                .map_err(|_| GenerationError("variable index exceeds DIMACS range".into()))?;
            if lit.positive {
                out.push_str(&format!("{signed} "));
            } else {
                out.push_str(&format!("-{signed} "));
            }
        }
        out.push_str("0\n");
    }
    Ok(out.into_bytes())
}

fn metrics(formula: &Formula) -> Result<FormulaMetrics, GenerationError> {
    let mut histogram = BTreeMap::<u64, u64>::new();
    let mut literal_count = 0u64;
    for clause in &formula.clauses {
        let width = u64::try_from(clause.len())
            .map_err(|_| GenerationError("clause width conversion overflow".into()))?;
        literal_count = literal_count
            .checked_add(width)
            .ok_or_else(|| GenerationError("literal count overflow".into()))?;
        let count = histogram.entry(width).or_default();
        *count = count
            .checked_add(1)
            .ok_or_else(|| GenerationError("histogram count overflow".into()))?;
    }
    Ok(FormulaMetrics {
        variable_count: formula.variable_count as u64,
        clause_count: formula.clauses.len() as u64,
        literal_count,
        clause_width_histogram: histogram
            .into_iter()
            .map(|(width, clauses)| WidthCount { width, clauses })
            .collect(),
    })
}

fn digest(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn finish(
    family: &str,
    parameters: BTreeMap<String, u64>,
    seed: u64,
    planted_assignment: Option<Vec<bool>>,
    formula: Formula,
) -> Result<GeneratedInstance, GenerationError> {
    let bytes = dimacs_bytes(&formula)?;
    let parsed = parse_dimacs(
        std::str::from_utf8(&bytes)
            .map_err(|e| GenerationError(format!("generated DIMACS is not UTF-8: {e}")))?,
    )
    .map_err(|e| GenerationError(format!("generated DIMACS failed parse: {e}")))?;
    if parsed != formula {
        return Err(GenerationError(
            "generated DIMACS round-trip mismatch".into(),
        ));
    }
    let formula_metrics = metrics(&parsed)?;
    let metadata = GeneratorMetadata {
        version: GENERATOR_VERSION.into(),
        family: family.into(),
        parameters,
        seed,
        planted_assignment,
        sha256: digest(&bytes),
        byte_count: bytes.len() as u64,
    };
    Ok(GeneratedInstance {
        dimacs: bytes,
        formula: parsed,
        metrics: formula_metrics,
        metadata,
    })
}

pub fn generate(spec: &GeneratorSpec) -> Result<GeneratedInstance, GenerationError> {
    match *spec {
        GeneratorSpec::RandomKcnf {
            variables,
            clauses,
            width,
            seed,
        } => {
            validate_kcnf(variables, clauses, width)?;
            let mut rng = SplitMix64(seed);
            let mut result = Vec::with_capacity(clauses as usize);
            for _ in 0..clauses {
                let mut clause = Vec::with_capacity(width as usize);
                for _ in 0..width {
                    clause.push(literal(rng.below(variables) + 1, rng.bit()));
                }
                result.push(clause);
            }
            finish(
                "random_kcnf",
                BTreeMap::from([
                    ("variables".into(), variables as u64),
                    ("clauses".into(), clauses as u64),
                    ("width".into(), width as u64),
                ]),
                seed,
                None,
                Formula {
                    variable_count: variables as usize,
                    clauses: result,
                },
            )
        }
        GeneratorSpec::PlantedKcnf {
            variables,
            clauses,
            width,
            seed,
        } => {
            validate_kcnf(variables, clauses, width)?;
            let mut rng = SplitMix64(seed);
            let planted: Vec<bool> = (0..variables).map(|_| rng.bit()).collect();
            let mut result = Vec::with_capacity(clauses as usize);
            for _ in 0..clauses {
                let mut clause = Vec::with_capacity(width as usize);
                for _ in 0..width {
                    let variable = rng.below(variables);
                    clause.push(literal(variable + 1, rng.bit()));
                }
                // Force the first literal to be true under the planted assignment.
                let variable = clause[0].variable_index;
                clause[0].positive = planted[variable];
                result.push(clause);
            }
            finish(
                "planted_kcnf",
                BTreeMap::from([
                    ("variables".into(), variables as u64),
                    ("clauses".into(), clauses as u64),
                    ("width".into(), width as u64),
                ]),
                seed,
                Some(planted),
                Formula {
                    variable_count: variables as usize,
                    clauses: result,
                },
            )
        }
        GeneratorSpec::GraphColoring {
            vertices,
            colors,
            extra_edges,
            seed,
        } => {
            if vertices == 0 || colors < 2 {
                return Err(GenerationError(
                    "graph coloring requires vertices >= 1 and colors >= 2".into(),
                ));
            }
            if vertices > 500 || colors > 16 {
                return Err(GenerationError(
                    "graph coloring limits are vertices <= 500 and colors <= 16".into(),
                ));
            }
            let variables = vertices.checked_mul(colors).ok_or_else(|| {
                GenerationError("vertex/color variable multiplication overflow".into())
            })?;
            if variables > MAX_VARIABLES {
                return Err(GenerationError(
                    "graph coloring variable cap exceeded".into(),
                ));
            }
            let mut edges = BTreeMap::<(u32, u32), ()>::new();
            for v in 0..vertices.saturating_sub(1) {
                edges.insert((v, v + 1), ());
            }
            let max_edges = vertices.saturating_mul(vertices.saturating_sub(1)) / 2;
            let requested = u64::try_from(edges.len())
                .unwrap_or(u64::MAX)
                .checked_add(extra_edges as u64)
                .ok_or_else(|| GenerationError("edge count overflow".into()))?;
            if requested > max_edges as u64 {
                return Err(GenerationError(
                    "requested graph edges exceed simple-graph capacity".into(),
                ));
            }
            let mut rng = SplitMix64(seed);
            let mut attempts = 0u64;
            while edges.len() < requested as usize {
                let a = rng.below(vertices);
                let b = rng.below(vertices);
                if a != b {
                    edges.insert((a.min(b), a.max(b)), ());
                }
                attempts += 1;
                if attempts > (requested.saturating_mul(100).saturating_add(1000)) {
                    return Err(GenerationError(
                        "unable to construct requested graph edge set".into(),
                    ));
                }
            }
            let mut clauses = Vec::new();
            for vertex in 0..vertices {
                clauses.push(
                    (0..colors)
                        .map(|color| literal(vertex * colors + color + 1, true))
                        .collect(),
                );
                for a in 0..colors {
                    for b in (a + 1)..colors {
                        clauses.push(vec![
                            literal(vertex * colors + a + 1, false),
                            literal(vertex * colors + b + 1, false),
                        ]);
                    }
                }
            }
            for &(a, b) in edges.keys() {
                for color in 0..colors {
                    clauses.push(vec![
                        literal(a * colors + color + 1, false),
                        literal(b * colors + color + 1, false),
                    ]);
                }
            }
            if clauses.len() as u64 > MAX_CLAUSES as u64
                || clauses.iter().map(|c| c.len() as u64).sum::<u64>() > MAX_LITERALS
            {
                return Err(GenerationError(
                    "graph-derived formula exceeds configured limits".into(),
                ));
            }
            finish(
                "graph_coloring",
                BTreeMap::from([
                    ("vertices".into(), vertices as u64),
                    ("colors".into(), colors as u64),
                    ("edges".into(), edges.len() as u64),
                    ("extra_edges".into(), extra_edges as u64),
                ]),
                seed,
                None,
                Formula {
                    variable_count: variables as usize,
                    clauses,
                },
            )
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{is_well_formed, verify_assignment};

    #[test]
    fn dimacs_serialization_preserves_positive_and_negative_literal_signs() {
        let formula = Formula {
            variable_count: 3,
            clauses: vec![vec![literal(1, true), literal(2, false), literal(3, true)]],
        };
        let bytes = dimacs_bytes(&formula).unwrap();
        assert_eq!(
            std::str::from_utf8(&bytes).unwrap(),
            "p cnf 3 1\\n1 -2 3 0\\n"
        );
    }

    #[test]
    fn random_generator_replays_byte_identically_and_metrics_match_parse() {
        let spec = GeneratorSpec::RandomKcnf {
            variables: 20,
            clauses: 50,
            width: 3,
            seed: 12345,
        };
        let a = generate(&spec).unwrap();
        let b = generate(&spec).unwrap();
        assert_eq!(a.dimacs, b.dimacs);
        assert_eq!(a.metadata.sha256, b.metadata.sha256);
        assert_eq!(a.metadata.byte_count, a.dimacs.len() as u64);
        assert_eq!(a.metrics.variable_count, a.formula.variable_count as u64);
        assert_eq!(a.metrics.clause_count, a.formula.clauses.len() as u64);
        assert!(is_well_formed(&a.formula));
        let parsed = parse_dimacs(std::str::from_utf8(&a.dimacs).unwrap()).unwrap();
        assert_eq!(a.metrics, metrics(&parsed).unwrap());
    }

    #[test]
    fn planted_generator_emits_satisfied_formula_and_replay() {
        let spec = GeneratorSpec::PlantedKcnf {
            variables: 16,
            clauses: 40,
            width: 4,
            seed: 9,
        };
        let a = generate(&spec).unwrap();
        let assignment = a.metadata.planted_assignment.as_ref().unwrap();
        assert!(verify_assignment(&a.formula, assignment));
        assert_eq!(a.dimacs, generate(&spec).unwrap().dimacs);
    }

    #[test]
    fn graph_coloring_generator_is_deterministic_and_well_formed() {
        let spec = GeneratorSpec::GraphColoring {
            vertices: 8,
            colors: 3,
            extra_edges: 4,
            seed: 7,
        };
        let a = generate(&spec).unwrap();
        assert_eq!(a.dimacs, generate(&spec).unwrap().dimacs);
        assert!(is_well_formed(&a.formula));
        assert_eq!(a.metrics.clause_count, a.formula.clauses.len() as u64);
    }

    #[test]
    fn rejects_invalid_ranges_and_resource_caps_without_panicking() {
        assert!(generate(&GeneratorSpec::RandomKcnf {
            variables: 0,
            clauses: 1,
            width: 1,
            seed: 0
        })
        .is_err());
        assert!(generate(&GeneratorSpec::RandomKcnf {
            variables: 2,
            clauses: 1,
            width: 3,
            seed: 0
        })
        .is_err());
        assert!(generate(&GeneratorSpec::RandomKcnf {
            variables: 2,
            clauses: MAX_CLAUSES + 1,
            width: 1,
            seed: 0
        })
        .is_err());
        assert!(generate(&GeneratorSpec::GraphColoring {
            vertices: 0,
            colors: 3,
            extra_edges: 0,
            seed: 0
        })
        .is_err());
        assert!(generate(&GeneratorSpec::GraphColoring {
            vertices: 10,
            colors: 1,
            extra_edges: 0,
            seed: 0
        })
        .is_err());
    }
}
