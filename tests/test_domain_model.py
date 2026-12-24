import unittest

from imia.domain_model import (
    CONTRACT_VERSION,
    VERIFICATION_SCHEMA,
    get_domain_contract,
    list_domain_contracts,
    validate_independent_verification,
    validate_model_submission,
)


class DomainModelTests(unittest.TestCase):
    def test_six_contracts_are_registered(self):
        self.assertEqual(len(list_domain_contracts()), 6)
        self.assertEqual(len({item.problem_id for item in list_domain_contracts()}), 6)

    def test_contracts_have_scope_and_acceptance_requirements(self):
        for contract in list_domain_contracts():
            with self.subTest(problem_id=contract.problem_id):
                self.assertTrue(contract.target_statement)
                self.assertTrue(contract.model_scope)
                self.assertTrue(contract.required_components)
                self.assertTrue(contract.prohibited_substitutes)

    def test_smoke_probe_cannot_be_mislabeled_as_domain_faithful(self):
        contract = get_domain_contract("riemann-hypothesis")
        model = {
            "problem_id": contract.problem_id,
            "contract_version": CONTRACT_VERSION,
            "experiment_class": "DOMAIN_FAITHFUL_BOUNDED",
            "target_statement": contract.target_statement,
            "model_scope": contract.model_scope,
            "assumptions": [],
            "components": {},
        }
        errors = validate_model_submission(model)
        self.assertTrue(any("missing required domain components" in item for item in errors))

    def test_smoke_test_requires_explicit_scope(self):
        contract = get_domain_contract("navier-stokes")
        model = {
            "problem_id": contract.problem_id,
            "contract_version": CONTRACT_VERSION,
            "experiment_class": "SMOKE_TEST_ONLY",
            "target_statement": contract.target_statement,
            "model_scope": contract.model_scope,
            "assumptions": [],
            "components": {},
        }
        self.assertIn("smoke_test_scope is required for smoke-test records",
                      validate_model_submission(model))

    def test_unknown_contract_and_bad_version_fail_closed(self):
        self.assertIn("unknown problem_id", validate_model_submission({"problem_id": "unknown"}))
        contract = get_domain_contract("hodge-conjecture")
        model = {
            "problem_id": contract.problem_id,
            "contract_version": "old",
            "experiment_class": "SMOKE_TEST_ONLY",
            "target_statement": contract.target_statement,
            "model_scope": contract.model_scope,
            "assumptions": [],
            "components": {},
            "smoke_test_scope": "triangle boundary identity",
        }
        self.assertTrue(validate_model_submission(model))

    def test_independent_verification_requires_separate_implementation(self):
        digest = "a" * 64
        record = {
            "schema": VERIFICATION_SCHEMA,
            "verification_mode": "INDEPENDENT_IMPLEMENTATION",
            "candidate_implementation_id": "solver-v1",
            "verifier_implementation_id": "reference-v1",
            "frozen_input_sha256": digest,
            "candidate_output_sha256": digest,
            "verifier_output_sha256": digest,
            "separate_authoring_attested": True,
            "comparison_method": "exact canonical JSON equality",
            "outcome": "MATCH",
        }
        result = validate_independent_verification(record)
        self.assertTrue(result["valid"])
        self.assertEqual(result["classification"], "INDEPENDENT_REPRODUCTION_CANDIDATE")
        self.assertFalse(result["claim_promotion"])
        record["verifier_implementation_id"] = record["candidate_implementation_id"]
        self.assertFalse(validate_independent_verification(record)["valid"])
        record["verifier_implementation_id"] = "reference-v1"
        record["verifier_output_sha256"] = "b" * 64
        self.assertFalse(validate_independent_verification(record)["valid"])

    def test_same_runtime_replay_is_not_independent(self):
        result = validate_independent_verification({
            "schema": VERIFICATION_SCHEMA,
            "verification_mode": "SAME_RUNTIME_REPLAY",
        })
        self.assertFalse(result["valid"])
        self.assertEqual(result["classification"], "NOT_INDEPENDENT")


if __name__ == "__main__":
    unittest.main()
