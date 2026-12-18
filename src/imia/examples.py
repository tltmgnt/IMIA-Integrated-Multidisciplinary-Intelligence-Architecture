"""Synthetic biology-network example; not empirical biological data."""
from .contracts import ScientificSystem, Node, Edge, Constraint

def biology_pair():
    observed = ScientificSystem(
        "biology-observed", "Synthetic observed network", "biology",
        nodes=[Node("gene_A", "Gene A", "gene"), Node("protein_B", "Protein B", "protein")],
        edges=[Edge("gene_A", "protein_B", "encodes")],
        constraints=[Constraint("C1", "Protein has source gene", "unknown")],
        assumptions=["Synthetic demonstration only."],
    )
    target = ScientificSystem(
        "biology-target", "Synthetic target network", "biology",
        nodes=[Node("gene_A", "Gene A", "gene"), Node("protein_B", "Protein B", "protein"),
               Node("metabolite_C", "Metabolite C", "metabolite")],
        edges=[Edge("gene_A", "protein_B", "encodes"),
               Edge("protein_B", "metabolite_C", "catalyzes")],
        constraints=[Constraint("C1", "Protein has source gene", "satisfied")],
        assumptions=["Synthetic target for testing only."],
    )
    return observed, target
