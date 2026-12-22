from copy import deepcopy
import sys
from imia.lean_execution_capture import capture, digest
from imia.lean_artifact_replay import replay_capture


def fixture(tmp_path):
    c = capture(b"theorem t : True := True.intro", lean_command=(sys.executable, "-c", "print('ok')"),
                project_dir=tmp_path, project_digest="a"*64, toolchain_digest="b"*64)
    kw = dict(source_digest=digest(c["artifacts"]["source"]), project_digest="a"*64,
              toolchain_digest="b"*64, manifest_digest=c["manifest_sha256"])
    return c, kw


def test_replay(tmp_path):
    c, kw = fixture(tmp_path)
    r = replay_capture(c, **kw)
    assert r["accepted"]
    assert r["proof_validity"] == "NOT_ASSESSED"
    assert r["authentication"] == "NOT_ASSESSED"


def test_modified_output(tmp_path):
    c, kw = fixture(tmp_path)
    c["artifacts"]["stdout"] = b"changed"
    assert not replay_capture(c, **kw)["accepted"]


def test_modified_manifest(tmp_path):
    c, kw = fixture(tmp_path)
    c["manifest"]["returncode"] = 1
    assert not replay_capture(c, **kw)["accepted"]


def test_wrong_source(tmp_path):
    c, kw = fixture(tmp_path)
    kw["source_digest"] = "c"*64
    assert not replay_capture(c, **kw)["accepted"]


def test_missing_artifact(tmp_path):
    c, kw = fixture(tmp_path)
    del c["artifacts"]["stderr"]
    assert not replay_capture(c, **kw)["accepted"]


def test_wrong_environment(tmp_path):
    c, kw = fixture(tmp_path)
    kw["toolchain_digest"] = "c"*64
    assert not replay_capture(c, **kw)["accepted"]
