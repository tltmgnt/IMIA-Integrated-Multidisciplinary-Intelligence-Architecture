//! Deterministic graph baselines for CNF structural experiments.
//!
//! Conventions:
//! - Primal vertices are variables; two variables are adjacent iff they occur
//!   together in at least one clause.
//! - Dual vertices are clauses; two clauses are adjacent iff they share a
//!   variable.
//! - Incidence vertices are variables [0,n) followed by clauses [n,n+m);
//!   an edge joins a variable to each clause in which it occurs.
//! - Repeated occurrences of a variable in one clause create one graph edge.
//!   Literal polarity is ignored by all three graph constructions.

use std::collections::{BTreeSet, VecDeque};

use crate::Formula;

/// A finite, undirected, simple graph with canonical sorted adjacency lists.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SimpleGraph {
    pub adjacency: Vec<Vec<usize>>,
}

impl SimpleGraph {
    fn from_edges(vertex_count: usize, edges: BTreeSet<(usize, usize)>) -> Self {
        let mut adjacency = vec![Vec::new(); vertex_count];
        for (left, right) in edges {
            if left != right {
                adjacency[left].push(right);
                adjacency[right].push(left);
            }
        }
        for neighbors in &mut adjacency {
            neighbors.sort_unstable();
            neighbors.dedup();
        }
        Self { adjacency }
    }

    pub fn vertex_count(&self) -> usize {
        self.adjacency.len()
    }

    pub fn edge_count(&self) -> usize {
        self.adjacency.iter().map(Vec::len).sum::<usize>() / 2
    }

    pub fn degrees(&self) -> Vec<usize> {
        self.adjacency.iter().map(Vec::len).collect()
    }

    /// Connected-component count, including isolated vertices.
    pub fn component_count(&self) -> usize {
        let mut seen = vec![false; self.vertex_count()];
        let mut count = 0;
        for start in 0..self.vertex_count() {
            if seen[start] {
                continue;
            }
            count += 1;
            seen[start] = true;
            let mut queue = VecDeque::from([start]);
            while let Some(vertex) = queue.pop_front() {
                for &neighbor in &self.adjacency[vertex] {
                    if !seen[neighbor] {
                        seen[neighbor] = true;
                        queue.push_back(neighbor);
                    }
                }
            }
        }
        count
    }
}

/// The three standard graph representations of one CNF formula.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CnfGraphs {
    pub primal: SimpleGraph,
    pub dual: SimpleGraph,
    pub incidence: SimpleGraph,
    /// Incidence vertex IDs [0, variable_count) are variables;
    /// IDs [variable_count, variable_count + clause_count) are clauses.
    pub variable_count: usize,
    pub clause_count: usize,
}

/// Construct primal, dual, and incidence graphs from a well-formed CNF.
///
/// Returns an error rather than silently dropping out-of-range variables.
pub fn build_cnf_graphs(formula: &Formula) -> Result<CnfGraphs, String> {
    if !crate::is_well_formed(formula) {
        return Err("cannot build CNF graphs: formula has out-of-range variable index".into());
    }

    let n = formula.variable_count;
    let m = formula.clauses.len();
    let mut primal_edges = BTreeSet::new();
    let mut dual_edges = BTreeSet::new();
    let mut incidence_edges = BTreeSet::new();
    let mut clauses_by_variable = vec![Vec::new(); n];

    for (clause_index, clause) in formula.clauses.iter().enumerate() {
        let variables: BTreeSet<usize> = clause
            .iter()
            .map(|literal| literal.variable_index)
            .collect();

        for &variable in &variables {
            incidence_edges.insert((variable, n + clause_index));
            clauses_by_variable[variable].push(clause_index);
        }

        let variables: Vec<usize> = variables.into_iter().collect();
        for i in 0..variables.len() {
            for j in (i + 1)..variables.len() {
                primal_edges.insert((variables[i], variables[j]));
            }
        }
    }

    for clauses in clauses_by_variable {
        for i in 0..clauses.len() {
            for j in (i + 1)..clauses.len() {
                dual_edges.insert((clauses[i], clauses[j]));
            }
        }
    }

    Ok(CnfGraphs {
        primal: SimpleGraph::from_edges(n, primal_edges),
        dual: SimpleGraph::from_edges(m, dual_edges),
        incidence: SimpleGraph::from_edges(n + m, incidence_edges),
        variable_count: n,
        clause_count: m,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Formula, Literal};

    fn lit(variable_index: usize, positive: bool) -> Literal {
        Literal {
            variable_index,
            positive,
        }
    }

    #[test]
    fn builds_all_three_graphs_with_documented_vertex_conventions() {
        let formula = Formula {
            variable_count: 3,
            clauses: vec![
                vec![lit(0, true), lit(1, false)],
                vec![lit(1, true), lit(2, true)],
            ],
        };
        let graphs = build_cnf_graphs(&formula).unwrap();

        assert_eq!(graphs.primal.vertex_count(), 3);
        assert_eq!(graphs.primal.edge_count(), 2);
        assert_eq!(graphs.primal.adjacency, vec![vec![1], vec![0, 2], vec![1]]);

        assert_eq!(graphs.dual.vertex_count(), 2);
        assert_eq!(graphs.dual.edge_count(), 1);
        assert_eq!(graphs.dual.adjacency, vec![vec![1], vec![0]]);

        assert_eq!(graphs.incidence.vertex_count(), 5);
        assert_eq!(graphs.incidence.edge_count(), 4);
        assert_eq!(graphs.incidence.adjacency[0], vec![3]);
        assert_eq!(graphs.incidence.adjacency[1], vec![3, 4]);
        assert_eq!(graphs.incidence.adjacency[2], vec![4]);
        assert_eq!(graphs.incidence.adjacency[3], vec![0, 1]);
        assert_eq!(graphs.incidence.adjacency[4], vec![1, 2]);
    }

    #[test]
    fn duplicate_literals_and_polarity_do_not_duplicate_graph_edges() {
        let formula = Formula {
            variable_count: 2,
            clauses: vec![
                vec![lit(0, true), lit(0, false), lit(1, true)],
                vec![lit(1, false)],
            ],
        };
        let graphs = build_cnf_graphs(&formula).unwrap();
        assert_eq!(graphs.primal.edge_count(), 1);
        assert_eq!(graphs.dual.edge_count(), 1);
        assert_eq!(graphs.incidence.edge_count(), 3);
    }

    #[test]
    fn isolated_vertices_and_empty_formula_are_counted() {
        let formula = Formula {
            variable_count: 3,
            clauses: vec![vec![]],
        };
        let graphs = build_cnf_graphs(&formula).unwrap();
        assert_eq!(graphs.primal.component_count(), 3);
        assert_eq!(graphs.dual.component_count(), 1);
        assert_eq!(graphs.incidence.component_count(), 4);

        let empty = Formula {
            variable_count: 0,
            clauses: vec![],
        };
        let empty_graphs = build_cnf_graphs(&empty).unwrap();
        assert_eq!(empty_graphs.primal.component_count(), 0);
        assert_eq!(empty_graphs.dual.component_count(), 0);
        assert_eq!(empty_graphs.incidence.vertex_count(), 0);
    }

    #[test]
    fn degree_summaries_and_shared_variable_pairs_are_deterministic() {
        // Every pair of clauses shares at least one variable. The first two
        // share both variables 0 and 1, but must still produce one dual edge.
        let formula = Formula {
            variable_count: 3,
            clauses: vec![
                vec![lit(0, true), lit(1, true)],
                vec![lit(1, false), lit(0, false)],
                vec![lit(0, true), lit(1, false), lit(2, true)],
            ],
        };
        let graphs = build_cnf_graphs(&formula).unwrap();

        assert_eq!(graphs.primal.degrees(), vec![2, 2, 2]);
        assert_eq!(graphs.primal.edge_count(), 3);
        assert_eq!(graphs.dual.degrees(), vec![2, 2, 2]);
        assert_eq!(graphs.dual.edge_count(), 3);
        assert_eq!(
            graphs.dual.adjacency,
            vec![vec![1, 2], vec![0, 2], vec![0, 1]]
        );
        assert_eq!(graphs.incidence.degrees(), vec![3, 3, 1, 2, 2, 3]);
        assert_eq!(graphs.incidence.edge_count(), 7);
    }

    #[test]
    fn rejects_out_of_range_variables() {
        let formula = Formula {
            variable_count: 1,
            clauses: vec![vec![lit(1, true)]],
        };
        assert!(build_cnf_graphs(&formula).is_err());
    }
}
