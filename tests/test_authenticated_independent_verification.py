import unittest
from dataclasses import replace

from imia.formal_statement_registry import FormalStatementRegistry, register_statement
from imia.mathematical_benchmark import run_benchmark
from imia.millennium_adapters import list_problem_adapters
from imia.problem_benchmark_corpus import build_problem_benchmark_corpus, evaluate_problem_benchmark
from imia.reproduction_audit import EnvironmentFingerprint, ReproductionRun
from imia.independent_mathematical_review import (
    CandidateCaseBinding, create_independent_case_review,
    create_case_reproduction_attestation,
)
from imia.authenticated_independent_verification import (
    VerificationPrincipal, VerificationTrustPolicy, sign_review, sign_reproduction,
    assess_authenticated_independent_verification,
    validate_authenticated_verification_report,
)

FORMAL_SOURCE = "a" * 64
EVIDENCE = "b" * 64


def setup_inputs():
    registry = FormalStatementRegistry()
    for adapter in list_problem_adapters(include_solved=True):
        registry = register_statement(
            registry, problem_id=adapter.problem_id,
            statement_id=adapter.problem_id + "-registered",
            source_reference="fixture:" + adapter.problem_id,
            source_bytes=("source:" + adapter.problem_id).encode(),
            statement_text="Synthetic statement for " + adapter.problem_id,
            assumptions=("synthetic assumption",), scope="synthetic fixture only",
        )
    corpus = build_problem_benchmark_corpus(registry, benchmark_id="auth-review-161")
    benchmark = run_benchmark(
        corpus.benchmark_id, tuple(x.to_benchmark_case() for x in corpus.cases),
        lambda case, stage: {"status": "PASS", "evidence": {"case": case.case_id, "stage": stage}},
    )
    evaluation = evaluate_problem_benchmark(corpus, registry, benchmark)
    bindings = tuple(CandidateCaseBinding(
        case_id=x.case_id, candidate_id="candidate:" + x.case_id,
        benchmark_result_sha256=x.result_sha256,
        formal_source_sha256=FORMAL_SOURCE, evidence_sha256=EVIDENCE,
    ) for x in benchmark.case_results)
    return registry, corpus, benchmark, evaluation, bindings


def make_signed(case, binding, index, principals):
    review_principal = principals["review-" + str(index)]
    review = create_independent_case_review(
        review_id="review-" + str(index), case_id=case.case_id,
        statement_id=case.statement_id, statement_version=case.statement_version,
        statement_text_sha256=case.statement_text_sha256,
        source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
        benchmark_result_sha256=binding.benchmark_result_sha256,
        evidence_sha256=binding.evidence_sha256,
        reviewer_id=review_principal.subject_id, organization=review_principal.organization,
        decision="SUPPORT", review_scope="exact candidate review",
        rationale="Synthetic test review.",
    )
    run_principal = principals["runner-" + str(index)]
    run = ReproductionRun(
        run_id="run-" + str(index), case_id=case.case_id,
        environment_id="env-" + str(index), runner_id=run_principal.subject_id,
        fingerprint=EnvironmentFingerprint(
            source_sha256=FORMAL_SOURCE, toolchain={"lean": "4.12.0"},
            dependencies={"mathlib": "v4.12.0"}, platform="linux", architecture="x86_64",
        ),
        outcome="COMPLETED_WITH_EVIDENCE",
        result_sha256=binding.benchmark_result_sha256, evidence_sha256=EVIDENCE,
    )
    reproduction = create_case_reproduction_attestation(
        run=run, statement_id=case.statement_id,
        statement_version=case.statement_version,
        statement_text_sha256=case.statement_text_sha256,
        source_sha256=case.source_sha256, candidate_id=binding.candidate_id,
        benchmark_result_sha256=binding.benchmark_result_sha256,
        evidence_sha256=EVIDENCE,
    )
    return sign_review(review, review_principal.key_id, review_principal.secret), sign_reproduction(
        reproduction, run_principal.key_id, run_principal.secret
    )


def make_policy():
    principals = {}
    for i in range(3):
        principals["review-" + str(i)] = VerificationPrincipal(
            key_id="rk" + str(i), subject_id="reviewer-" + str(i),
            organization="org-" + str(i), secret="review-secret-" + str(i),
            scopes=("MATHEMATICAL_REVIEW",),
        )
        principals["runner-" + str(i)] = VerificationPrincipal(
            key_id="xk" + str(i), subject_id="runner-" + str(i),
            organization="runner-org-" + str(i), secret="runner-secret-" + str(i),
            scopes=("REPRODUCTION_RUN",),
        )
    return principals, VerificationTrustPolicy(
        policy_id="trusted-fixture-policy",
        principals=tuple(principals.values()),
    )


class AuthenticatedIndependentVerificationTests(unittest.TestCase):
    def test_signed_reviews_and_reproductions_are_accepted(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        case, binding = corpus.cases[0], bindings[0]
        pairs = [make_signed(case, binding, i, principals) for i in range(3)]
        report = assess_authenticated_independent_verification(
            policy=policy, corpus=corpus, statement_registry=registry,
            benchmark_report=benchmark, corpus_evaluation=evaluation,
            candidate_bindings=bindings,
            signed_reviews=tuple(x[0] for x in pairs),
            signed_reproductions=tuple(x[1] for x in pairs),
        )
        self.assertEqual(report.signed_review_count, 3)
        self.assertEqual(report.signed_reproduction_count, 3)
        self.assertEqual(report.underlying_report.case_count, 7)
        validate_authenticated_verification_report(report)

    def test_tampered_review_signature_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        signed, _ = make_signed(corpus.cases[0], bindings[0], 0, principals)
        with self.assertRaisesRegex(ValueError, "signature verification failed"):
            assess_authenticated_independent_verification(
                policy=policy, corpus=corpus, statement_registry=registry,
                benchmark_report=benchmark, corpus_evaluation=evaluation,
                candidate_bindings=bindings, signed_reviews=(replace(signed, signature="0" * 64),),
                signed_reproductions=(),
            )

    def test_tampered_reproduction_signature_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        _, signed = make_signed(corpus.cases[0], bindings[0], 0, principals)
        with self.assertRaisesRegex(ValueError, "signature verification failed"):
            assess_authenticated_independent_verification(
                policy=policy, corpus=corpus, statement_registry=registry,
                benchmark_report=benchmark, corpus_evaluation=evaluation,
                candidate_bindings=bindings, signed_reviews=(),
                signed_reproductions=(replace(signed, signature="0" * 64),),
            )

    def test_revoked_key_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        signed, _ = make_signed(corpus.cases[0], bindings[0], 0, principals)
        revoked = tuple(replace(x, revoked=True) if x.key_id == signed.key_id else x for x in policy.principals)
        policy = replace(policy, principals=revoked)
        with self.assertRaisesRegex(ValueError, "revoked"):
            assess_authenticated_independent_verification(
                policy=policy, corpus=corpus, statement_registry=registry,
                benchmark_report=benchmark, corpus_evaluation=evaluation,
                candidate_bindings=bindings, signed_reviews=(signed,), signed_reproductions=(),
            )

    def test_wrong_scope_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        signed, _ = make_signed(corpus.cases[0], bindings[0], 0, principals)
        changed = tuple(replace(x, scopes=("REPRODUCTION_RUN",)) if x.key_id == signed.key_id else x for x in policy.principals)
        with self.assertRaisesRegex(ValueError, "lacks required scope"):
            assess_authenticated_independent_verification(
                policy=replace(policy, principals=changed), corpus=corpus,
                statement_registry=registry, benchmark_report=benchmark,
                corpus_evaluation=evaluation, candidate_bindings=bindings,
                signed_reviews=(signed,), signed_reproductions=(),
            )

    def test_identity_must_match_trusted_principal(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        signed, _ = make_signed(corpus.cases[0], bindings[0], 0, principals)
        changed_review = replace(signed.review, reviewer_id="impostor", review_sha256="")
        from imia.independent_mathematical_review import _digest
        changed_review = replace(changed_review, review_sha256=_digest(changed_review.payload()))
        from imia.authenticated_independent_verification import _signature, _review_payload
        changed = replace(signed, review=changed_review, signature=_signature(
            principals["review-0"].secret, _review_payload(changed_review)
        ))
        with self.assertRaisesRegex(ValueError, "subject does not match"):
            assess_authenticated_independent_verification(
                policy=policy, corpus=corpus, statement_registry=registry,
                benchmark_report=benchmark, corpus_evaluation=evaluation,
                candidate_bindings=bindings, signed_reviews=(changed,), signed_reproductions=(),
            )

    def test_duplicate_signed_review_id_is_rejected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        signed, _ = make_signed(corpus.cases[0], bindings[0], 0, principals)
        with self.assertRaisesRegex(ValueError, "duplicate signed review"):
            assess_authenticated_independent_verification(
                policy=policy, corpus=corpus, statement_registry=registry,
                benchmark_report=benchmark, corpus_evaluation=evaluation,
                candidate_bindings=bindings, signed_reviews=(signed, signed),
                signed_reproductions=(),
            )

    def test_report_digest_tampering_is_detected(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        report = assess_authenticated_independent_verification(
            policy=policy, corpus=corpus, statement_registry=registry,
            benchmark_report=benchmark, corpus_evaluation=evaluation,
            candidate_bindings=bindings, signed_reviews=(), signed_reproductions=(),
        )
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            validate_authenticated_verification_report(replace(report, report_sha256="0" * 64))

    def test_proof_validity_cannot_be_promoted(self):
        registry, corpus, benchmark, evaluation, bindings = setup_inputs()
        principals, policy = make_policy()
        report = assess_authenticated_independent_verification(
            policy=policy, corpus=corpus, statement_registry=registry,
            benchmark_report=benchmark, corpus_evaluation=evaluation,
            candidate_bindings=bindings, signed_reviews=(), signed_reproductions=(),
        )
        with self.assertRaisesRegex(ValueError, "cannot promote"):
            validate_authenticated_verification_report(replace(report, proof_validity="PROVED"))


if __name__ == "__main__":
    unittest.main()
