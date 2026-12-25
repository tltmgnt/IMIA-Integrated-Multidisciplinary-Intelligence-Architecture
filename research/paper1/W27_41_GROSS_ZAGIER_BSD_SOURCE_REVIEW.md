# W27.41 — Gross–Zagier source review for the BSD campaign

**Source status:** `REVIEWED_CLAIM_SCOPED` for one primary result only.  
**Campaign status:** no general BSD proof is claimed.

## Bibliographic identity

Benedict H. Gross and Don B. Zagier, “Heegner points and derivatives of L-series,” *Inventiones mathematicae* 84 (1986), 225–320. DOI: https://doi.org/10.1007/BF01388809. An online copy of the original paper was retrieved and inspected.

## Exact result reviewed

- **Theorem 6.3, pp. 230–231:** relates (L'(f,\chi,1)) to the canonical height of the (f)-isotypical Heegner divisor component (c_{\chi,f}), with constants and normalizations as stated in the paper.
- **Theorem 7.3, §7:** under (L(E,1)=0) and the paper's modular-form assumptions for the elliptic curve, produces a rational point (P\in E(\mathbb Q)) and a relation (L'(E,1)=\alpha\,\Omega\,\langle P,P\rangle), where (\alpha\in\mathbb Q^*\). In particular, if (L'(E,1)\ne0), then (E(\mathbb Q)) contains a point of infinite order.

The source's definitions and hypotheses include the weight-2 newform setting, an imaginary quadratic field with odd square-free discriminant prime to the level, the Heegner-point congruence condition, and the associated class-field and height normalizations.

## Scope boundary

This is a genuine theorem-level contribution in a restricted rank-one/first-derivative setting. It does **not** establish the full BSD rank equality for every elliptic curve over \(\mathbb Q\), nor the unrestricted leading-coefficient formula with all arithmetic factors. The proof-obligation ledger must retain those as open obligations.

## Integrity and reproduction

The online source text was reviewed; no local copy is archived in this commit, so no SHA-256 is asserted. This source review is not an independent reproduction of Gross–Zagier, and it does not count as a proof of the Millennium conjecture.

The machine-readable source record is appended to `source-provenance/birch-swinnerton-dyer.json`.
