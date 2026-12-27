import Mathlib
import IMIA.Complexity.CNFDecoderSizeBounds
import IMIA.Complexity.CNFCertificate

/-!
# Gate B2: the concrete binary SAT language and assignment verifier

Malformed encodings are rejected. A valid instance is a canonical CNF
serialization, and a certificate is exactly one Boolean value per declared
variable. This module proves verifier correctness and the certificate-size
bound. It does not yet provide a TM2 polynomial-time implementation witness.
-/

namespace IMIA.Complexity

/-- The binary language of canonical encodings of satisfiable CNF formulas.
Every malformed or non-canonical bitstring is outside the language. -/
def SAT_bin : BinaryLanguage :=
  { bits | ∃ formula : CNFFormula,
      decodeCNFFormula bits = some formula ∧ CNFSatisfiable formula }

/-- Decode the instance first; reject malformed encodings, otherwise check
the proposed assignment with the exact finite CNF assignment checker. -/
def satBinVerifier (bits assignment : List Bool) : Bool :=
  match decodeCNFFormula bits with
  | none => false
  | some formula => cnfAssignmentVerifier formula assignment

/-- Exact characterization of acceptance by the binary SAT verifier. -/
theorem satBinVerifier_correct (bits assignment : List Bool) :
    satBinVerifier bits assignment = true ↔
      ∃ formula : CNFFormula,
        decodeCNFFormula bits = some formula ∧
        assignment.length = formula.variableCount ∧
        evalCNF formula assignment = true := by
  unfold satBinVerifier
  cases hdecode : decodeCNFFormula bits with
  | none =>
      simp [hdecode]
  | some formula =>
      simp [hdecode, cnfAssignmentVerifier_correct]

/-- The binary language is recognized exactly by existence of an accepted
assignment certificate. This is the concrete NP-verifier correctness
statement; the TM2 runtime witness remains a separate obligation. -/
theorem mem_SAT_bin_iff_exists_satBinVerifier
    (bits : List Bool) :
    bits ∈ SAT_bin ↔
      ∃ assignment : List Bool,
        satBinVerifier bits assignment = true := by
  constructor
  · rintro ⟨formula, hdecode, assignment, hlength, heval⟩
    exact ⟨assignment,
      (satBinVerifier_correct bits assignment).2
        ⟨formula, hdecode, hlength, heval⟩⟩
  · rintro ⟨assignment, hverify⟩
    obtain ⟨formula, hdecode, hlength, heval⟩ :=
      (satBinVerifier_correct bits assignment).1 hverify
    exact ⟨formula, hdecode, assignment, hlength, heval⟩

/-- Every accepted SAT certificate has at most as many bits as the
serialized instance. The result composes exact assignment length with
Gate B1's decoder variable-count bound. -/
theorem satBinVerifier_certificate_length_le_input_length
    (bits assignment : List Bool)
    (hverify : satBinVerifier bits assignment = true) :
    assignment.length ≤ bits.length := by
  obtain ⟨formula, hdecode, hlength, _heval⟩ :=
    (satBinVerifier_correct bits assignment).1 hverify
  have hvariables :=
    decodeCNFFormula_success_variableCount_le_input_length
      bits formula hdecode
  simpa [hlength] using hvariables

end IMIA.Complexity
