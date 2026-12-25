# W27.53 — Polynomial composition bridge for binary certificate verification

## Result

For verifier V with certificate-size polynomial p and machine runtime polynomial T, define

- q(X) = 2X + 1 + p(X), the polynomial majorant for encoded input length;
- R(X) = T(q(X)), represented formally by Polynomial.comp.

For every accepted certificate c for word x, the encoding length is at most q(|x|). Monotonicity of natural-coefficient polynomial evaluation then bounds the verifier's runtime by R(|x|). Thus one polynomial bounds all accepted-certificate verifier runs in terms of the original instance length.

## Formal declarations

- `BinaryNPVerifier.encodedLengthPolynomial`
- `BinaryNPVerifier.eval_encodedLengthPolynomial`
- `BinaryNPVerifier.instanceRuntimePolynomial`
- `BinaryNPVerifier.runtime_bound_in_instance_length`
- `BinaryNPVerifier.uniform_instance_runtime_bound`

The result is uniform over all words and all accepted certificates because the certificate-size polynomial and verifier runtime polynomial are fixed fields of the verifier structure.

## Scope

This proves the polynomial-composition bound for the verifier interface. It does not by itself establish a concrete verifier for any language, prove NP-hardness, or resolve P vs NP. It does not treat bounded computation as proof. The Lean build and exact-head CI are required before this result is marked formally verified.
