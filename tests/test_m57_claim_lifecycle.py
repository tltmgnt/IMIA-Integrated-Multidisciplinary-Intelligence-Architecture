import pytest
from m55_attestation import Run, digest, manifest_id
from m56_reproduction_review import Review
from m57_claim_lifecycle import Claim, Registry


def evidence(label):
    m = {"claim": label, "scope": "propositional", "input_digest": digest(label.encode()),
         "expected_output_digest": digest(b"output")}
    mid = manifest_id(m)
    runs = [Run(mid, "a", "1", "op-a", "env-a", "PASS", digest(b"output")),
            Run(mid, "b", "1", "op-b", "env-b", "PASS", digest(b"output"))]
    return m, runs, Review(mid, "reviewer", True, True, "APPROVE")


def test_dependency_revocation():
    a, b = evidence("a"), evidence("b")
    reg = Registry()
    reg.register(Claim("a", manifest_id(a[0])))
    reg.register(Claim("b", manifest_id(b[0]), ("a",)))
    reg.submit("b", *b)
    assert reg.status("b") == "BLOCKED"
    reg.submit("a", *a)
    assert reg.status("a") == reg.status("b") == "REVIEWED_CANDIDATE"
    reg.revoke(manifest_id(a[0]))
    assert reg.status("a") == "REVOKED"
    assert reg.status("b") == "BLOCKED"
    assert [d.version for d in reg.history("b")] == list(range(1, len(reg.history("b"))+1))


def test_manifest_and_dependency_constraints():
    a = evidence("a")
    reg = Registry()
    with pytest.raises(ValueError):
        reg.register(Claim("b", "manifest", ("missing",)))
    reg.register(Claim("a", manifest_id(a[0])))
    with pytest.raises(ValueError):
        reg.register(Claim("a", "other"))
    with pytest.raises(ValueError):
        reg.submit("a", *evidence("other"))
    reg.submit("a", *a)
    assert reg.status("a") == "REVIEWED_CANDIDATE"
    reg.revoke(a[0]["input_digest"])
    assert reg.status("a") == "REVOKED"


def test_evidence_snapshot():
    a = evidence("a")
    reg = Registry()
    reg.register(Claim("a", manifest_id(a[0])))
    reg.submit("a", *a)
    a[0]["claim"] = "mutated"
    a[1].clear()
    reg.revoke("unrelated")
    assert reg.status("a") == "REVIEWED_CANDIDATE"
