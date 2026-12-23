import unittest

from imia.semantic_claim_alignment import SemanticClaimAlignmentEngine, SemanticAlignmentError


class SemanticClaimAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.engine = SemanticClaimAlignmentEngine()
        self.ontology = [
            {"concept_id":"BIO:001","preferred_label":"body mass","aliases":["mass of body","body weight"],"domain":"biology"},
            {"concept_id":"PHY:001","preferred_label":"mass","aliases":["inertial mass"],"domain":"physics"},
            {"concept_id":"REL:001","preferred_label":"increases","aliases":["raises","elevates"],"domain":"relation"},
            {"concept_id":"OUT:001","preferred_label":"blood pressure","aliases":["arterial pressure"],"domain":"physiology"},
        ]
        self.claims = [
            {"claim_id":"C1","source_id":"S1","subject":"body weight","predicate":"raises",
             "object":"arterial pressure","scope":"adult cohort","quantity":{"value":1000,"unit":"g"}},
            {"claim_id":"C2","source_id":"S2","subject":"body mass","predicate":"increases",
             "object":"blood pressure","scope":"adult cohort","quantity":{"value":1,"unit":"kg"}},
        ]

    def tearDown(self):
        self.engine.close()

    def run_alignment(self, claims=None, ontology=None):
        return self.engine.align(alignment_id="A1", ontology_version="test-1",
            ontology_concepts=self.ontology if ontology is None else ontology,
            claims=self.claims if claims is None else claims)

    def test_aliases_create_candidate_alignment(self):
        report = self.run_alignment()
        self.assertEqual(report["input_counts"]["mapped_claims"], 2)
        self.assertEqual(len(report["candidate_alignments"]), 1)
        self.assertEqual(report["candidate_alignments"][0]["semantic_equivalence_status"],
                         "CANDIDATE_EQUIVALENCE_REQUIRES_SCOPE_AND_EXPERT_REVIEW")

    def test_original_terms_are_preserved(self):
        claim = self.run_alignment()["normalized_claims"][0]
        self.assertEqual(claim["original_proposition"]["subject"], "body weight")
        self.assertEqual(claim["normalized_terms"]["subject"]["preferred_label"], "body mass")

    def test_registry_preserves_every_alias(self):
        report = self.run_alignment()
        concept = next(c for c in report["ontology_concepts"] if c["concept_id"] == "BIO:001")
        self.assertEqual(concept["aliases"], ["body weight", "mass of body"])

    def test_mass_units_normalize_to_same_value(self):
        result = self.run_alignment()["candidate_alignments"][0]["quantity_comparison"]
        self.assertEqual(result["status"], "UNIT_NORMALIZED_VALUES_MATCH")
        self.assertEqual(result["base_values"], ["1"])

    def test_unknown_unit_is_not_guessed(self):
        claims = [dict(self.claims[0], quantity={"value":3,"unit":"stones"})]
        result = self.run_alignment(claims)["candidate_alignments"][0]["quantity_comparison"]
        self.assertEqual(result["status"], "UNKNOWN_UNIT_REQUIRES_REVIEW")

    def test_incompatible_dimensions_are_flagged(self):
        claims = [dict(self.claims[0], quantity={"value":1,"unit":"kg"}),
                  dict(self.claims[1], quantity={"value":1,"unit":"m"})]
        result = self.run_alignment(claims)["candidate_alignments"][0]["quantity_comparison"]
        self.assertEqual(result["status"], "INCOMPATIBLE_DIMENSIONS")

    def test_ambiguous_alias_remains_unresolved(self):
        ontology = self.ontology + [
            {"concept_id":"MED:002","preferred_label":"body mass index","aliases":["mass"],"domain":"medicine"}]
        claims = [dict(self.claims[0], subject="mass")]
        report = self.run_alignment(claims, ontology)
        self.assertEqual(report["normalized_claims"][0]["alignment_status"],
                         "AMBIGUOUS_TERMS_REQUIRE_REVIEW")
        self.assertIsNone(report["normalized_claims"][0]["normalized_proposition_key"])

    def test_unmapped_term_remains_unresolved(self):
        report = self.run_alignment([dict(self.claims[0], object="unknown biomarker")])
        self.assertEqual(report["normalized_claims"][0]["alignment_status"],
                         "UNMAPPED_TERMS_REQUIRE_REVIEW")

    def test_scope_is_not_declared_equivalent(self):
        report = self.run_alignment([dict(self.claims[1], scope="pediatric cohort")])
        self.assertFalse(report["candidate_alignments"][0]["scope_equivalence_verified"])

    def test_duplicate_concept_ids_rejected(self):
        ontology = self.ontology + [dict(self.ontology[0])]
        with self.assertRaises(SemanticAlignmentError):
            self.run_alignment(ontology=ontology)

    def test_duplicate_claim_ids_rejected(self):
        with self.assertRaises(SemanticAlignmentError):
            self.run_alignment([self.claims[0], dict(self.claims[1], claim_id="C1")])

    def test_non_finite_quantity_rejected(self):
        with self.assertRaises(SemanticAlignmentError):
            self.run_alignment([dict(self.claims[0], quantity={"value":"NaN","unit":"kg"})])

    def test_temperature_affine_conversion(self):
        claims = [dict(self.claims[0], quantity={"value":0,"unit":"degC"}),
                  dict(self.claims[1], quantity={"value":273.15,"unit":"K"})]
        result = self.run_alignment(claims)["candidate_alignments"][0]["quantity_comparison"]
        self.assertEqual(result["status"], "UNIT_NORMALIZED_VALUES_MATCH")

    def test_append_only_ledger(self):
        self.run_alignment()
        self.run_alignment()
        self.assertEqual(self.engine.verify_ledger()["records_checked"], 2)
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM semantic_alignment_reports")


if __name__ == "__main__":
    unittest.main()
