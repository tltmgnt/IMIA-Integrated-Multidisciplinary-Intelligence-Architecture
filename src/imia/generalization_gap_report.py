"""Connect a polynomial argument to the G6–G8 gap analyzer."""
from imia.polynomial_generalization import construct_generalization
from imia.proof_gap_g6_g8 import Obligation, analyze


def report(certificate):
    argument = construct_generalization(certificate)
    nodes = [
        Obligation("domain", "G7", "Justify evaluation for every integer",
                   domain="all integers"),
        Obligation("translation", "G8", "Verify evaluation preserves coefficient equality",
                   requires=("domain",), domain="all integers",
                   source_theory="Z[x]", target_theory="integer evaluation"),
        Obligation("proof", "G6", "Formally check the general evaluation argument",
                   requires=("translation",), domain="all integers"),
    ]
    return {"argument": argument, "gap_analysis": analyze(nodes),
            "formal_review_required": True, "theorem_established": False}


if __name__ == "__main__":
    import json
    from imia.identity_certificate import construct
    print(json.dumps(report(construct([1, 2, 1], [1, 2, 1])), indent=2))
