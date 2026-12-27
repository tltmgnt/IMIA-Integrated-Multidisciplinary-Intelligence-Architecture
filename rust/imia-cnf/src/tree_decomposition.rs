//! Independent verification of tree-decomposition certificates.
//!
//! A successful check certifies a tree decomposition and therefore an upper
//! bound on graph treewidth. It does not certify optimality or compute exact
//! treewidth. The empty graph uses width 0 by convention in this crate.

use std::collections::{BTreeSet, VecDeque};

use crate::SimpleGraph;

/// A proposed tree decomposition of a graph.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TreeDecomposition {
    /// Vertex set in each decomposition-tree node.
    pub bags: Vec<Vec<usize>>,
    /// Undirected edges on bag indices.
    pub tree_edges: Vec<(usize, usize)>,
}

/// Check a decomposition and return its certified width.
///
/// Verifies graph validity, vertex and edge coverage, that the bag-index
/// graph is a tree, and the running-intersection property. A returned width
/// is an upper bound on treewidth, not an optimality certificate. The cost
/// of constructing the decomposition is outside this verifier.
pub fn verify_tree_decomposition(
    graph: &SimpleGraph,
    decomposition: &TreeDecomposition,
) -> Result<usize, String> {
    let vertex_count = graph.vertex_count();

    for (vertex, neighbors) in graph.adjacency.iter().enumerate() {
        let unique: BTreeSet<usize> = neighbors.iter().copied().collect();
        if unique.len() != neighbors.len() {
            return Err(format!("graph vertex {vertex} has duplicate neighbors"));
        }
        for &neighbor in neighbors {
            if neighbor >= vertex_count {
                return Err(format!("graph edge ({vertex}, {neighbor}) is out of range"));
            }
            if neighbor == vertex {
                return Err(format!("graph has self-loop at vertex {vertex}"));
            }
            if !graph.adjacency[neighbor].contains(&vertex) {
                return Err(format!(
                    "graph edge ({vertex}, {neighbor}) is not symmetric"
                ));
            }
        }
    }

    let bag_count = decomposition.bags.len();
    if bag_count == 0 {
        return Err("decomposition must contain at least one bag".into());
    }

    let mut bag_sets = Vec::with_capacity(bag_count);
    for (bag_index, bag) in decomposition.bags.iter().enumerate() {
        let set: BTreeSet<usize> = bag.iter().copied().collect();
        if set.len() != bag.len() {
            return Err(format!("bag {bag_index} contains duplicate vertices"));
        }
        if let Some(&vertex) = set.iter().find(|&&v| v >= vertex_count) {
            return Err(format!(
                "bag {bag_index} contains out-of-range vertex {vertex}"
            ));
        }
        bag_sets.push(set);
    }

    let mut tree_adjacency = vec![Vec::new(); bag_count];
    let mut normalized_edges = BTreeSet::new();
    for &(left, right) in &decomposition.tree_edges {
        if left >= bag_count || right >= bag_count {
            return Err(format!(
                "decomposition-tree edge ({left}, {right}) is out of range"
            ));
        }
        if left == right {
            return Err(format!("decomposition tree has self-loop at bag {left}"));
        }
        let edge = if left < right {
            (left, right)
        } else {
            (right, left)
        };
        if !normalized_edges.insert(edge) {
            return Err(format!(
                "decomposition tree repeats edge ({}, {})",
                edge.0, edge.1
            ));
        }
        tree_adjacency[left].push(right);
        tree_adjacency[right].push(left);
    }

    if normalized_edges.len() != bag_count - 1 {
        return Err(format!(
            "decomposition tree must have {} edges, found {}",
            bag_count - 1,
            normalized_edges.len()
        ));
    }

    let mut reached = vec![false; bag_count];
    let mut queue = VecDeque::from([0]);
    reached[0] = true;
    while let Some(node) = queue.pop_front() {
        for &neighbor in &tree_adjacency[node] {
            if !reached[neighbor] {
                reached[neighbor] = true;
                queue.push_back(neighbor);
            }
        }
    }
    if reached.iter().any(|seen| !seen) {
        return Err("decomposition-tree bag graph is disconnected".into());
    }

    let mut bags_containing = vec![Vec::new(); vertex_count];
    for (bag_index, bag) in bag_sets.iter().enumerate() {
        for &vertex in bag {
            bags_containing[vertex].push(bag_index);
        }
    }

    for (vertex, containing_bags) in bags_containing.iter().enumerate() {
        if containing_bags.is_empty() {
            return Err(format!("graph vertex {vertex} is absent from every bag"));
        }
        let allowed: BTreeSet<usize> = containing_bags.iter().copied().collect();
        let start = containing_bags[0];
        let mut seen = BTreeSet::from([start]);
        let mut queue = VecDeque::from([start]);
        while let Some(node) = queue.pop_front() {
            for &neighbor in &tree_adjacency[node] {
                if allowed.contains(&neighbor) && seen.insert(neighbor) {
                    queue.push_back(neighbor);
                }
            }
        }
        if seen.len() != allowed.len() {
            return Err(format!(
                "bags containing graph vertex {vertex} do not form a connected subtree"
            ));
        }
    }

    // Start with every graph edge uncovered, then remove edges witnessed
    // together in a bag. This avoids scanning every bag separately for every
    // graph edge (which would cost O(|E| * number_of_bags)).
    let mut uncovered_edges = BTreeSet::new();
    for (vertex, neighbors) in graph.adjacency.iter().enumerate() {
        for &neighbor in neighbors.iter().filter(|&&neighbor| vertex < neighbor) {
            uncovered_edges.insert((vertex, neighbor));
        }
    }

    for bag in &bag_sets {
        for &vertex in bag {
            for &neighbor in graph.adjacency[vertex]
                .iter()
                .filter(|&&neighbor| vertex < neighbor && bag.contains(&neighbor))
            {
                uncovered_edges.remove(&(vertex, neighbor));
            }
        }
    }

    if let Some(&(vertex, neighbor)) = uncovered_edges.iter().next() {
        return Err(format!(
            "graph edge ({vertex}, {neighbor}) is not covered by any bag"
        ));
    }

    let max_bag_size = bag_sets.iter().map(BTreeSet::len).max().unwrap_or(0);
    Ok(max_bag_size.saturating_sub(1))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn graph(adjacency: Vec<Vec<usize>>) -> SimpleGraph {
        SimpleGraph { adjacency }
    }

    fn decomposition(bags: Vec<Vec<usize>>, tree_edges: Vec<(usize, usize)>) -> TreeDecomposition {
        TreeDecomposition { bags, tree_edges }
    }

    #[test]
    fn verifies_path_decomposition_and_returns_upper_bound() {
        let path = graph(vec![vec![1], vec![0, 2], vec![1]]);
        let td = decomposition(vec![vec![0, 1], vec![1, 2]], vec![(0, 1)]);
        assert_eq!(verify_tree_decomposition(&path, &td), Ok(1));
    }

    #[test]
    fn verifies_single_bag_clique_decomposition() {
        let triangle = graph(vec![vec![1, 2], vec![0, 2], vec![0, 1]]);
        let td = decomposition(vec![vec![0, 1, 2]], vec![]);
        assert_eq!(verify_tree_decomposition(&triangle, &td), Ok(2));
    }

    #[test]
    fn accepts_empty_graph_with_one_empty_bag_by_convention() {
        let empty = graph(vec![]);
        let td = decomposition(vec![vec![]], vec![]);
        assert_eq!(verify_tree_decomposition(&empty, &td), Ok(0));
    }

    #[test]
    fn rejects_missing_vertex_and_uncovered_edge() {
        let path = graph(vec![vec![1], vec![0, 2], vec![1]]);
        let missing = decomposition(vec![vec![0, 1]], vec![]);
        assert!(verify_tree_decomposition(&path, &missing)
            .unwrap_err()
            .contains("vertex 2 is absent"));

        let uncovered = decomposition(vec![vec![0], vec![1], vec![2]], vec![(0, 1), (1, 2)]);
        assert!(verify_tree_decomposition(&path, &uncovered)
            .unwrap_err()
            .contains("edge (0, 1) is not covered"));
    }

    #[test]
    fn rejects_disconnected_vertex_occurrences() {
        let one_vertex = graph(vec![vec![]]);
        let td = decomposition(vec![vec![0], vec![], vec![0]], vec![(0, 1), (1, 2)]);
        assert!(verify_tree_decomposition(&one_vertex, &td)
            .unwrap_err()
            .contains("do not form a connected subtree"));
    }

    #[test]
    fn rejects_non_tree_bag_graphs() {
        let one_vertex = graph(vec![vec![]]);
        let disconnected = decomposition(vec![vec![0], vec![], vec![]], vec![(0, 1)]);
        assert!(verify_tree_decomposition(&one_vertex, &disconnected)
            .unwrap_err()
            .contains("must have 2 edges"));

        let cyclic = decomposition(vec![vec![0], vec![], vec![]], vec![(0, 1), (1, 2), (2, 0)]);
        assert!(verify_tree_decomposition(&one_vertex, &cyclic)
            .unwrap_err()
            .contains("must have 2 edges"));
    }

    #[test]
    fn rejects_malformed_graph_and_bag_indices() {
        let asymmetric = graph(vec![vec![1], vec![]]);
        let td = decomposition(vec![vec![0, 1]], vec![]);
        assert!(verify_tree_decomposition(&asymmetric, &td)
            .unwrap_err()
            .contains("not symmetric"));

        let valid = graph(vec![vec![]]);
        let bad_bag = decomposition(vec![vec![1]], vec![]);
        assert!(verify_tree_decomposition(&valid, &bad_bag)
            .unwrap_err()
            .contains("out-of-range vertex"));
    }

    #[test]
    fn rejects_out_of_range_and_self_loop_tree_edges() {
        let one_vertex = graph(vec![vec![]]);

        let out_of_range = decomposition(vec![vec![0]], vec![(0, 1)]);
        assert!(verify_tree_decomposition(&one_vertex, &out_of_range)
            .unwrap_err()
            .contains("tree edge (0, 1) is out of range"));

        let self_loop = decomposition(vec![vec![0]], vec![(0, 0)]);
        assert!(verify_tree_decomposition(&one_vertex, &self_loop)
            .unwrap_err()
            .contains("self-loop at bag 0"));
    }

    #[test]
    fn rejects_out_of_range_and_self_loop_graph_edges() {
        let out_of_range = graph(vec![vec![1]]);
        let td = decomposition(vec![vec![0]], vec![]);
        assert!(verify_tree_decomposition(&out_of_range, &td)
            .unwrap_err()
            .contains("graph edge (0, 1) is out of range"));

        let self_loop = graph(vec![vec![0]]);
        assert!(verify_tree_decomposition(&self_loop, &td)
            .unwrap_err()
            .contains("self-loop at vertex 0"));
    }

    #[test]
    fn rejects_duplicate_graph_adjacency_entries() {
        let duplicate = graph(vec![vec![1, 1], vec![0]]);
        let td = decomposition(vec![vec![0, 1]], vec![]);
        assert!(verify_tree_decomposition(&duplicate, &td)
            .unwrap_err()
            .contains("duplicate neighbors"));
    }

    #[test]
    fn empty_graph_accepts_a_tree_of_empty_bags_by_convention() {
        let empty = graph(vec![]);
        let td = decomposition(vec![vec![], vec![]], vec![(0, 1)]);
        assert_eq!(verify_tree_decomposition(&empty, &td), Ok(0));
    }

    #[test]
    fn rejects_duplicate_bag_vertices_and_duplicate_tree_edges() {
        let one_vertex = graph(vec![vec![]]);
        let duplicate_vertex = decomposition(vec![vec![0, 0]], vec![]);
        assert!(verify_tree_decomposition(&one_vertex, &duplicate_vertex)
            .unwrap_err()
            .contains("duplicate vertices"));

        let duplicate_edge = decomposition(vec![vec![0], vec![]], vec![(0, 1), (1, 0)]);
        assert!(verify_tree_decomposition(&one_vertex, &duplicate_edge)
            .unwrap_err()
            .contains("repeats edge"));
    }
}
