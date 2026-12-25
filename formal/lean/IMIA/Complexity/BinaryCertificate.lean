import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.BinaryDecision

/-!
# W27.52: binary certificates and polynomial-time verification

The verifier receives a pair (instance, certificate), encoded as a
self-delimiting unary-length prefix followed by the instance and certificate.
A certificate-size polynomial is uniform over all accepted certificates.
The verifier itself is represented by a Mathlib polynomial-time TM2 witness
on the encoded pair.

The formal interface keeps the verifier's runtime polynomial measured
against the complete encoded pair. Deriving an explicit polynomial bound
in the instance length uses the certificate-size polynomial and is the next
algebraic bridge; it is not silently assumed here.
-/

namespace IMIA.Complexity

/-- Encode (instance, certificate) by a unary instance-length prefix,
a false delimiter, then the instance and certificate bits. -/
def encodeBinaryPair (instance certificate : List Bool) : List Bool :=
  List.replicate instance.length true ++ [false] ++ instance ++ certificate

/-- Exact size of the unary-delimited pair encoding. -/
theorem length_encodeBinaryPair (instance certificate : List Bool) :
    (encodeBinaryPair instance certificate).length =
      2 * instance.length + 1 + certificate.length := by
  simp [encodeBinaryPair]
  omega

/-- A binary NP verifier: exact existential-certificate correctness,
a uniform polynomial certificate-size bound, and a polynomial-time
FinTM2 implementation on the encoded (instance, certificate) pair. -/
structure BinaryNPVerifier (L : BinaryLanguage) where
  verify : List Bool → List Bool → Bool
  correct : ∀ word, word ∈ L ↔ ∃ certificate, verify word certificate = true
  certificateSizePolynomial : Polynomial ℕ
  certificateSizeBound : ∀ word certificate,
    verify word certificate = true →
      certificate.length ≤ Polynomial.eval word.length certificateSizePolynomial
  machine :
    Turing.TM2ComputableInPolyTime
      (fun pair : List Bool × List Bool =>
        encodeBinaryPair pair.1 pair.2)
      encodeDecisionBit
      (fun pair => verify pair.1 pair.2)

/-- The machine's runtime polynomial is measured against the actual
length of the encoded instance/certificate pair. -/
def BinaryNPVerifier.runtimePolynomial {L : BinaryLanguage}
    (V : BinaryNPVerifier L) : Polynomial ℕ :=
  V.machine.time

/-- Concrete time-bounded execution witness for a verifier input pair. -/
def BinaryNPVerifier.outputs_verifier_within_time
    {L : BinaryLanguage} (V : BinaryNPVerifier L)
    (pair : List Bool × List Bool) :
    Turing.TM2OutputsInTime V.machine.tm
      (List.map V.machine.inputAlphabet.invFun
        (encodeBinaryPair pair.1 pair.2))
      (some (List.map V.machine.outputAlphabet.invFun
        (encodeDecisionBit (V.verify pair.1 pair.2))))
      (Polynomial.eval (encodeBinaryPair pair.1 pair.2).length
        V.machine.time) :=
  V.machine.outputsFun pair

/-- Every accepted certificate is bounded by the same polynomial
in the original instance length. -/
theorem BinaryNPVerifier.accepted_certificate_size
    {L : BinaryLanguage} (V : BinaryNPVerifier L)
    (word certificate : List Bool)
    (hverify : V.verify word certificate = true) :
    certificate.length ≤
      Polynomial.eval word.length V.certificateSizePolynomial :=
  V.certificateSizeBound word certificate hverify

/-- The total encoded input length is bounded using the original
instance length and the verifier's certificate-size polynomial. -/
theorem BinaryNPVerifier.encoded_pair_length_bound
    {L : BinaryLanguage} (V : BinaryNPVerifier L)
    (word certificate : List Bool)
    (hverify : V.verify word certificate = true) :
    (encodeBinaryPair word certificate).length ≤
      2 * word.length + 1 +
        Polynomial.eval word.length V.certificateSizePolynomial := by
  rw [length_encodeBinaryPair]
  have hsize := V.certificateSizeBound word certificate hverify
  omega

/-- Membership is equivalent to existence of a polynomially bounded
accepted certificate. This is a consequence of exact verifier correctness
and the uniform certificate-size condition. -/
theorem BinaryNPVerifier.mem_iff_bounded_certificate
    {L : BinaryLanguage} (V : BinaryNPVerifier L) (word : List Bool) :
    word ∈ L ↔
      ∃ certificate,
        V.verify word certificate = true ∧
        certificate.length ≤
          Polynomial.eval word.length V.certificateSizePolynomial := by
  constructor
  · intro hmem
    obtain ⟨certificate, hverify⟩ := (V.correct word).1 hmem
    exact ⟨certificate, hverify,
      V.certificateSizeBound word certificate hverify⟩
  · rintro ⟨certificate, hverify, _hsize⟩
    exact (V.correct word).2 ⟨certificate, hverify⟩

/-- Binary NP is represented by existence of a verifier satisfying
the exact correctness, certificate-size, and machine-time interfaces. -/
def BinaryNP (L : BinaryLanguage) : Prop :=
  Nonempty (BinaryNPVerifier L)

end IMIA.Complexity
