from imia.p_vs_np_sat_structure import CNF, DimacsError, normalize_cnf, structural_descriptor


def test_dimacs_parser_accepts_multiline_and_empty_clauses():
    formula = CNF.from_dimacs("c sample\np cnf 3 2\n1 -2\n0\n0\n")
    assert formula.variable_count == 3
    assert formula.clauses == ((1, -2), ())


def test_dimacs_parser_rejects_count_and_range_mismatches():
    try:
        CNF.from_dimacs("p cnf 1 2\n1 0\n")
    except DimacsError as error:
        assert "declared 2 clauses" in str(error)
    else:
        raise AssertionError("clause-count mismatch was accepted")

    try:
        CNF.from_dimacs("p cnf 1 1\n2 0\n")
    except DimacsError as error:
        assert "exceeds declared variable count" in str(error)
    else:
        raise AssertionError("out-of-range literal was accepted")


def test_normalization_preserves_empty_clause_and_audits_redundancy():
    original = CNF(3, ((1, 1, -2), (2, -2), (1, -2), ()))
    normalized, audit = normalize_cnf(original)
    assert normalized.clauses == ((1, -2), ())
    assert audit.duplicate_literals_removed == 1
    assert audit.tautological_clauses_removed == 1
    assert audit.duplicate_clauses_removed == 1


def test_descriptor_is_invariant_under_variable_and_clause_renaming():
    first = CNF(4, ((1, -2, 3), (-1, 4), (2, -4)))
    renamed = CNF(4, ((3, -1, 2), (-3, 4), (1, -4)))
    first_features = structural_descriptor(first)
    renamed_features = structural_descriptor(renamed)
    first_fingerprint = first_features["feature_fingerprint_sha256"]
    renamed_fingerprint = renamed_features["feature_fingerprint_sha256"]
    assert first_fingerprint == renamed_fingerprint


def test_descriptor_retains_isolated_declared_variables_and_marks_limits():
    result = structural_descriptor(CNF(3, ((1, 2),)))
    assert result["formula"]["variables"] == 3
    assert result["primal_graph"]["vertices"] == 3
    assert result["epistemic_state"] == "EXPLORATORY_ONLY"
    assert any("does not decide satisfiability" in item for item in result["limitations"])


def test_descriptor_cycle_rank_is_nonnegative_for_incidence_graph():
    result = structural_descriptor(CNF(3, ((1, 2), (2, 3), (1, 3))))
    graph = result["incidence_graph"]
    assert graph["cycle_rank"] == graph["edges"] - graph["vertices"] + graph["components"]
    assert graph["cycle_rank"] >= 0
