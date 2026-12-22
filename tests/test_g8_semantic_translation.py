import unittest

from imia.g8_semantic_translation import (
    build_translation_certificate, verify_translation_certificate,
)


class G8SemanticTranslationTests(unittest.TestCase):
    def setUp(self):
        self.kwargs = {"source_id": "candidate-17", "source_sha256": "a" * 64}

    def test_certificate_binds_source_target_and_formal_preservation(self):
        cert = build_translation_certificate([4, -2, 7], **self.kwargs)
        p = cert["payload"]
        self.assertEqual(p["source"]["normalized_coefficients"], [4, -2, 7])
        self.assertEqual(p["target"]["representation"], "Lean Polynomial Int")
        self.assertEqual(p["preservation"]["evaluation_theorem"],
                         "IMIA.eval_imiaListPolynomial")
        self.assertEqual(p["preservation"]["semantic_reflection_theorem"],
                         "IMIA.finiteList_integer_semantics_iff")
        self.assertEqual(p["candidate_equivalence"], "NOT_ESTABLISHED")
        self.assertTrue(verify_translation_certificate(cert)["integrity_matches"])

    def test_trailing_zero_normalization_is_stable(self):
        a = build_translation_certificate([4, -2, 7], **self.kwargs)
        b = build_translation_certificate([4, -2, 7, 0, 0], **self.kwargs)
        self.assertEqual(a, b)

    def test_rejects_missing_or_malformed_identity(self):
        with self.assertRaises(ValueError):
            build_translation_certificate([1], source_id="", source_sha256="a" * 64)
        with self.assertRaises(ValueError):
            build_translation_certificate([1], source_id="x", source_sha256="bad")

    def test_tampering_detected_and_never_promoted_to_proof(self):
        cert = build_translation_certificate([1, 2], **self.kwargs)
        cert["payload"]["preservation"]["finite_sample_is_proof"] = True
        result = verify_translation_certificate(cert)
        self.assertFalse(result["integrity_matches"])
        self.assertEqual(result["proof_validity"], "NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
