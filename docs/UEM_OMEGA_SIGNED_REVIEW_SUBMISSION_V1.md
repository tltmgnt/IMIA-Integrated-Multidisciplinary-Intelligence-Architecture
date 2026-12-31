# UEM-Ω signed review authorization receipt v1

## Purpose

This increment connects Ed25519 reviewer verification to a concrete authorization-receipt boundary. A receipt is emitted only after the semantic-review digest and enrolled reviewer signature verify.

## Receipt contract

The receipt binds the review ID and digest, reviewer identifier and enrolled key fingerprint, decision, and tested commit SHA. Its own SHA-256 digest detects accidental mutation only; because it is unkeyed, it does not provide adversarial tamper resistance or authenticate the receipt independently. The verifier rejects receipt mutation and rejects any receipt that claims canonical catalog mutation or a TECT-X decision.

## Assurance boundary

This is an authorization receipt, not a trusted timestamp, immutable transparency log, independent identity proof, reviewer enrollment mechanism, or TECT-X acceptance. The production key registry remains empty until independently vetted reviewer keys are enrolled through protected governance. A receipt only establishes that the signature verified against the registry state supplied at verification time. Registry history, trusted time, revocation-at-signing-time, identity assurance, expertise, independence, review correctness, and mathematical truth remain separate obligations.

No canonical catalog mutation or consequential action is performed.
