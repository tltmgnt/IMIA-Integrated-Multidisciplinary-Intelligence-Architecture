# W27.52 — Binary certificate encoding and verifier interface

## Formal additions

- `encodeBinaryPair`: unary instance-length prefix, delimiter, instance bits, certificate bits.
- `length_encodeBinaryPair`: exact encoded-size equation.
- `BinaryNPVerifier`: exact existential-certificate correctness, a uniform polynomial certificate-size bound, and a Mathlib polynomial-time TM2 witness for the verifier on encoded pairs.
- `accepted_certificate_size`: accepted certificates satisfy the declared polynomial bound.
- `encoded_pair_length_bound`: total encoded input length is controlled by instance length and the certificate-size polynomial.
- `mem_iff_bounded_certificate`: membership is equivalent to existence of an accepted certificate satisfying the size bound.
- `BinaryNP`: proposition-valued existence of such a verifier.

## Encoding and runtime semantics

For instance (x) and certificate (c), the encoding is
`1^|x| 0 x c`, so its exact length is (2|x|+1+|c|).
The verifier's Mathlib TM2 polynomial is measured against this complete
encoded input length, consistent with Mathlib's definition of
`TM2ComputableInPolyTime`.

## Deliberately open obligation

The formal module does not yet prove the polynomial-composition theorem
that substitutes the certificate-size polynomial into the verifier's
runtime polynomial to produce one explicit polynomial in `|x|`.
The length inequality is proved; the polynomial domination/composition
bridge is reserved for the next step. Do not interpret the interface as a
completed equivalence with every textbook presentation of NP until that
bridge and any encoding-equivalence obligations are discharged.

No bounded computation is accepted as proof. This does not resolve P vs NP.
