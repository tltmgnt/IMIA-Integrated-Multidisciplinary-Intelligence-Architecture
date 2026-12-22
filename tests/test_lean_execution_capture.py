import sys
from pathlib import Path
import pytest
from imia.lean_execution_capture import capture, digest


def run(tmp_path, script):
    return capture(b"theorem t : True := True.intro", lean_command=(sys.executable, "-c", script),
                   project_dir=tmp_path, project_digest="a"*64, toolchain_digest="b"*64)


def test_capture_success(tmp_path):
    r = run(tmp_path, "import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text())")
    assert r["manifest"]["status"] == "success"
    assert r["manifest"]["returncode"] == 0
    assert r["manifest"]["artifacts"]["source"] == digest(r["artifacts"]["source"])
    assert b"theorem t" in r["artifacts"]["stdout"]


def test_failure(tmp_path):
    r = run(tmp_path, "import sys; print('failed',file=sys.stderr); sys.exit(2)")
    assert r["manifest"]["status"] == "failed"
    assert r["manifest"]["returncode"] == 2
    assert b"failed" in r["artifacts"]["stderr"]


def test_timeout(tmp_path):
    r = capture(b"x", lean_command=(sys.executable, "-c", "import time; time.sleep(2)"),
                project_dir=tmp_path, project_digest="a"*64, toolchain_digest="b"*64, timeout=0.05)
    assert r["manifest"]["status"] == "timeout"


def test_bad_identity(tmp_path):
    with pytest.raises(ValueError):
        capture(b"x", lean_command=("lean",), project_dir=tmp_path,
                project_digest="invalid", toolchain_digest="b"*64)
