import Mathlib
import IMIA.Complexity.BinaryCertificate

/-!
# W27.53: polynomial runtime bound in the original instance length

The certificate-size polynomial is substituted into the verifier's
runtime polynomial. The resulting polynomial is a single uniform bound
in the original word length, not merely in the encoded pair length.
-/

namespace IMIA.Complexity

/-- Polynomial upper bound on the encoded verifier input length:
2*n + 1 + p(n), where p bounds accepted certificate length. -/
noncomputable def BinaryNPVerifier.encodedLengthPolynomial {L : BinaryLanguage}
    (V : BinaryNPVerifier L) : Polynomial ℕ :=
  2 * Polynomial.X + 1 + V.certificateSizePolynomial

/-- The encoded-length polynomial evaluates to the explicit length
majorant used in the certificate-size argument. -/
theorem BinaryNPVerifier.eval_encodedLengthPolynomial
    {L : BinaryLanguage} (V : BinaryNPVerifier L) (n : ℕ) :
    Polynomial.eval n V.encodedLengthPolynomial =
      2 * n + 1 + Polynomial.eval n V.certificateSizePolynomial := by
  simp [BinaryNPVerifier.encodedLengthPolynomial]

/-- The verifier's time polynomial composed with the encoded-length
polynomial is itself a polynomial in the original instance length. -/
noncomputable def BinaryNPVerifier.instanceRuntimePolynomial {L : BinaryLanguage}
    (V : BinaryNPVerifier L) : Polynomial ℕ :=
  V.runtimePolynomial.comp V.encodedLengthPolynomial

/-- Evaluation of a natural-coefficient polynomial is monotone on naturals. -/
theorem polynomial_eval_mono_nat (p : Polynomial ℕ) {a b : ℕ}
    (hab : a ≤ b) : Polynomial.eval a p ≤ Polynomial.eval b p := by
  rw [Polynomial.eval_eq_sum_range, Polynomial.eval_eq_sum_range]
  apply Finset.sum_le_sum
  intro i hi
  exact Nat.mul_le_mul_left _ (Nat.pow_le_pow_left hab _)

/-- For every accepted certificate, the actual verifier time bound on
the encoded pair is bounded by one polynomial evaluated at the original
instance length. -/
theorem BinaryNPVerifier.runtime_bound_in_instance_length
    {L : BinaryLanguage} (V : BinaryNPVerifier L)
    (word certificate : List Bool)
    (hverify : V.verify word certificate = true) :
    Polynomial.eval (encodeBinaryPair word certificate).length
        V.runtimePolynomial ≤
      Polynomial.eval word.length V.instanceRuntimePolynomial := by
  have hlen := V.encoded_pair_length_bound word certificate hverify
  have hmajor :
      (encodeBinaryPair word certificate).length ≤
        Polynomial.eval word.length V.encodedLengthPolynomial := by
    rw [V.eval_encodedLengthPolynomial]
    exact hlen
  calc
    Polynomial.eval (encodeBinaryPair word certificate).length
        V.runtimePolynomial
      ≤ Polynomial.eval
          (Polynomial.eval word.length V.encodedLengthPolynomial)
          V.runtimePolynomial :=
        polynomial_eval_mono_nat V.runtimePolynomial hmajor
    _ = Polynomial.eval word.length V.instanceRuntimePolynomial := by
      simp [BinaryNPVerifier.instanceRuntimePolynomial, Polynomial.eval_comp]

/-- The polynomial composition is a uniform original-input runtime
majorant for every accepted certificate. -/
theorem BinaryNPVerifier.uniform_instance_runtime_bound
    {L : BinaryLanguage} (V : BinaryNPVerifier L) :
    ∀ word certificate, V.verify word certificate = true →
      Polynomial.eval (encodeBinaryPair word certificate).length
          V.runtimePolynomial ≤
        Polynomial.eval word.length V.instanceRuntimePolynomial :=
  fun word certificate hverify =>
    V.runtime_bound_in_instance_length word certificate hverify

end IMIA.Complexity
