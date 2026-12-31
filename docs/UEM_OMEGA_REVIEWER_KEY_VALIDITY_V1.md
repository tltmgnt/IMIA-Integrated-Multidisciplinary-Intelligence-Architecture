# UEM-Ω reviewer key validity and revocation v1

## Verification-time contract

Every signature verification now requires an explicit UTC ISO-8601 `verification_time`. This value is supplied by the caller and is not treated as a trusted timestamp. The verifier requires each ACTIVE registry key to have a valid UTC `valid_from` and `valid_until`, with a non-empty half-open validity interval [valid_from, valid_until). Missing or malformed metadata fails closed.

An optional `revoked_at` timestamp makes the key unusable at and after that instant. A key whose status is REVOKED is always rejected. The caller-supplied verification instant must fall within the key validity interval and before any effective revocation instant. The authorization receipt records this supplied instant so downstream reviewers can see which policy-evaluation time was used.

## Limitations

This protects policy evaluation against malformed, expired, not-yet-valid, and time-effectively revoked registry entries. It does not make caller time trustworthy, prove when a signature was originally created, provide historical key-registry snapshots, or establish trusted timestamping. To validate signatures as-of signing time, the system still needs an independently authenticated timestamp and append-only registry history. Until then, verification-time policy must not be misrepresented as proof of signing-time validity.

No production keys are enrolled by this change. The production registry remains empty.
