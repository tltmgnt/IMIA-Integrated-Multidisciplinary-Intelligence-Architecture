from imia.trust_roots import TrustRootRecord, TrustRootRegistry


def root(**overrides):
    values = dict(
        trust_root_id="research-root", version=1,
        key_reference="kms://research/keys/root-1",
        algorithms=("Ed25519",),
        activated_at="2026-01-01T00:00:00Z",
    )
    values.update(overrides)
    return TrustRootRecord(**values)


def test_resolves_exact_version_and_allowed_algorithm():
    registry = TrustRootRegistry()
    registry.register(root())
    result = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-02-01T00:00:00Z",
        verification_time="2026-03-01T00:00:00Z",
    )
    assert result["accepted"]
    assert result["key_reference"].startswith("kms://")


def test_unknown_version_fails_closed():
    result = TrustRootRegistry().resolve(
        "missing", 1, "Ed25519",
        credential_issued_at="2026-02-01T00:00:00Z",
    )
    assert not result["accepted"]


def test_disallowed_algorithm_fails_closed():
    registry = TrustRootRegistry()
    registry.register(root())
    result = registry.resolve(
        "research-root", 1, "TEST-SIG",
        credential_issued_at="2026-02-01T00:00:00Z",
    )
    assert not result["accepted"]
    assert any("algorithm" in error for error in result["errors"])


def test_prospective_revocation_preserves_pre_revocation_credentials():
    registry = TrustRootRegistry()
    registry.register(root(
        revoked_at="2026-06-01T00:00:00Z", revocation_mode="prospective",
    ))
    historical = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-05-01T00:00:00Z",
        verification_time="2026-07-01T00:00:00Z",
    )
    future = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-06-01T00:00:00Z",
        verification_time="2026-07-01T00:00:00Z",
    )
    assert historical["accepted"]
    assert not future["accepted"]


def test_retroactive_revocation_rejects_historical_credentials():
    registry = TrustRootRegistry()
    registry.register(root(revoked_at="2026-06-01T00:00:00Z"))
    result = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-05-01T00:00:00Z",
        verification_time="2026-07-01T00:00:00Z",
    )
    assert not result["accepted"]


def test_expiry_and_activation_are_enforced():
    registry = TrustRootRegistry()
    registry.register(root(expires_at="2026-06-01T00:00:00Z"))
    before_activation = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2025-12-31T00:00:00Z",
        verification_time="2026-02-01T00:00:00Z",
    )
    after_expiry = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-02-01T00:00:00Z",
        verification_time="2026-07-01T00:00:00Z",
    )
    assert not before_activation["accepted"]
    assert not after_expiry["accepted"]


def test_versions_are_append_only_and_consecutive():
    registry = TrustRootRegistry()
    registry.register(root())
    registry.register(root(version=2, key_reference="kms://research/keys/root-2"))
    try:
        registry.register(root(version=2, key_reference="kms://research/keys/other"))
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate version must fail")
    try:
        registry.register(root(version=4, key_reference="kms://research/keys/root-4"))
    except ValueError:
        pass
    else:
        raise AssertionError("version gaps must fail")


def test_supersession_blocks_credentials_issued_after_cutover():
    registry = TrustRootRegistry()
    registry.register(root(
        superseded_at="2026-06-01T00:00:00Z", superseded_by="research-root-v2",
    ))
    result = registry.resolve(
        "research-root", 1, "Ed25519",
        credential_issued_at="2026-07-01T00:00:00Z",
        verification_time="2026-07-02T00:00:00Z",
    )
    assert not result["accepted"]
