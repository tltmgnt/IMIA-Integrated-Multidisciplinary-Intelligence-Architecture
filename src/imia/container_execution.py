"""Runtime-observed Docker policy verification before bounded worker execution."""
from __future__ import annotations
import json, os, platform, re, shutil, subprocess, tempfile, time
from pathlib import Path
from typing import Any
from imia.isolated_execution import _canonical, _digest, _digest_bytes

SCHEMA = "imia.container-execution.v2"
_PINNED_IMAGE = re.compile(r"^[^\s@]+@sha256:[0-9a-f]{64}$")

def _resolve_docker(runtime: str | None) -> str:
    if runtime not in (None, "docker"):
        raise RuntimeError("runtime-observed policy verification currently supports Docker Engine only")
    executable = shutil.which("docker")
    if not executable:
        raise RuntimeError("Docker Engine CLI unavailable; execution fails closed")
    return executable

def _run(command: list[str], timeout: float, input_bytes: bytes | None = None):
    return subprocess.run(command, input=input_bytes, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=timeout, check=False, shell=False, close_fds=True)

def _runtime_version(executable: str, timeout_seconds: float) -> str:
    r = _run([executable, "version", "--format", "{{.Client.Version}}"], min(timeout_seconds, 10.0))
    if r.returncode or not r.stdout.strip():
        raise RuntimeError("Docker version check failed")
    return r.stdout.decode("utf-8", errors="replace").strip()

def verify_inspected_policy(inspected: Any, *, image: str, workspace: str,
    memory_bytes: int, cpu_count: float, pids_limit: int, tmpfs_bytes: int,
    output_file_bytes: int, open_files: int) -> dict[str, Any]:
    """Verify effective Docker inspect fields; fail closed on any mismatch."""
    if isinstance(inspected, list):
        if len(inspected) != 1: raise ValueError("inspect response must contain exactly one container")
        inspected = inspected[0]
    if not isinstance(inspected, dict): raise ValueError("inspect response must be a container object")
    config, host = inspected.get("Config") or {}, inspected.get("HostConfig") or {}
    checks = {
        "image": config.get("Image") == image,
        "non_root_user": config.get("User") == "65532:65532",
        "network_none": host.get("NetworkMode") == "none",
        "read_only_root": host.get("ReadonlyRootfs") is True,
        "capabilities_dropped": "ALL" in (host.get("CapDrop") or []),
        "no_new_privileges": any(str(x).lower() in ("no-new-privileges", "no-new-privileges:true") for x in (host.get("SecurityOpt") or [])),
        "memory_limit": host.get("Memory") == memory_bytes,
        "cpu_limit": host.get("NanoCpus") == int(cpu_count * 1_000_000_000),
        "pids_limit": host.get("PidsLimit") == pids_limit,
        "tmpfs_limit": "/tmp" in (host.get("Tmpfs") or {}) and f"size={tmpfs_bytes}" in str(host["Tmpfs"]["/tmp"]),
        "file_size_limit": any(isinstance(x, dict) and x.get("Name") == "fsize" and x.get("Soft") == output_file_bytes and x.get("Hard") == output_file_bytes for x in (host.get("Ulimits") or [])),
        "open_files_limit": any(isinstance(x, dict) and x.get("Name") == "nofile" and x.get("Soft") == open_files and x.get("Hard") == open_files for x in (host.get("Ulimits") or [])),
        "not_privileged": host.get("Privileged") is False,
    }
    mounts = inspected.get("Mounts") or []
    bind_mounts = [mount for mount in mounts if mount.get("Type") == "bind"]
    other_mounts = [mount for mount in mounts if mount.get("Type") != "bind"]
    checks["only_workspace_mount"] = (
        len(bind_mounts) == 1
        and os.path.realpath(bind_mounts[0].get("Source", "")) == os.path.realpath(workspace)
        and bind_mounts[0].get("Destination") == "/work"
        and bind_mounts[0].get("RW") is True
        and all(mount.get("Type") == "tmpfs" and mount.get("Destination") == "/tmp"
                for mount in other_mounts)
    )
    failed = [k for k, v in checks.items() if not v]
    evidence = {"schema":"imia.runtime-policy-observation.v1","runtime":"docker",
        "checks":checks,"verified":not failed,"failed_checks":failed,
        "inspection_digest":_digest(inspected),"observation_kind":"LOCAL_DOCKER_INSPECT_BEFORE_START",
        "cryptographically_attested":False,"signature":None}
    if failed: raise RuntimeError("container runtime policy verification failed: " + ", ".join(failed))
    return evidence

def execute_container_backend(problem: dict[str, Any], *, primary_record: dict[str, Any],
    image: str, execution_id: str, max_states: int = 100_000,
    timeout_seconds: float = 30.0, memory_bytes: int = 1_073_741_824,
    cpu_count: float = 1.0, pids_limit: int = 64, tmpfs_bytes: int = 67_108_864,
    output_file_bytes: int = 1_048_576, open_files: int = 64,
    runtime: str | None = None) -> dict[str, Any]:
    """Create, inspect, verify, then start the digest-pinned fixed worker."""
    if not isinstance(problem, dict): raise ValueError("problem must be an object")
    if not isinstance(primary_record, dict) or primary_record.get("schema") != "imia.computational-experiment/1.0":
        raise ValueError("primary_record must be a retained IMIA experiment")
    if _digest(problem) != primary_record.get("problem_digest"):
        raise ValueError("primary experiment problem does not match reproduction input")
    if not isinstance(image, str) or not _PINNED_IMAGE.fullmatch(image):
        raise ValueError("image must be pinned by an immutable sha256 digest")
    if not isinstance(execution_id, str) or not execution_id.strip(): raise ValueError("execution_id must be non-empty")
    if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states <= 0: raise ValueError("max_states must be positive")
    for name, value in (("memory_bytes",memory_bytes),("pids_limit",pids_limit),("tmpfs_bytes",tmpfs_bytes),("output_file_bytes",output_file_bytes),("open_files",open_files)):
        if isinstance(value,bool) or not isinstance(value,int) or value <= 0: raise ValueError(f"{name} must be a positive integer")
    if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or timeout_seconds <= 0: raise ValueError("timeout_seconds must be positive")
    if isinstance(cpu_count,bool) or not isinstance(cpu_count,(int,float)) or not 0 < cpu_count <= 64: raise ValueError("cpu_count must be >0 and <=64")
    executable = _resolve_docker(runtime)
    runtime_version = _runtime_version(executable,float(timeout_seconds))
    request = _canonical({"problem":problem,"max_states":max_states,"resource_limits":{
        "cpu_seconds":max(1,int(timeout_seconds)),"memory_bytes":memory_bytes,
        "output_file_bytes":output_file_bytes,"open_files":open_files}}).encode()
    base = {"schema":SCHEMA,"execution_id":execution_id,"problem_digest":_digest(problem),
        "request_digest":_digest_bytes(request),"runtime":"docker","runtime_version":runtime_version,
        "image":image,"image_digest_pinned":True,"host_platform":platform.platform(),
        "resource_limits":{"memory_bytes":memory_bytes,"cpu_count":float(cpu_count),"pids_limit":pids_limit,
            "tmpfs_bytes":tmpfs_bytes,"output_file_bytes":output_file_bytes,"open_files":open_files,
            "wall_timeout_seconds":float(timeout_seconds)},
        "container_boundary":"OCI_SAME_HOST_SHARED_KERNEL","knowledge_promoted":False,
        "policy_activated":False,"scientific_truth_established":False,"requires_human_review":True}
    create = [executable,"create","--interactive","--network=none","--read-only","--cap-drop=ALL",
        "--security-opt=no-new-privileges","--pids-limit",str(pids_limit),"--memory",str(memory_bytes),
        "--cpus",str(cpu_count),"--user","65532:65532","--ulimit",f"fsize={output_file_bytes}:{output_file_bytes}",
        "--ulimit",f"nofile={open_files}:{open_files}","--tmpfs",f"/tmp:rw,noexec,nosuid,nodev,size={tmpfs_bytes}",
        "--workdir","/work"]
    started=time.time(); cid=None; evidence=None; stdout=b""; stderr=b""; rc=None; status="NOT_STARTED"; comparison="INSUFFICIENT_EVIDENCE"; result=None
    with tempfile.TemporaryDirectory(prefix="imia-container-") as workspace:
        os.chmod(workspace,0o777)
        create.extend(["--mount",f"type=bind,src={workspace},dst=/work,rw",image])
        try:
            made=_run(create,float(timeout_seconds))
            if made.returncode: raise RuntimeError("Docker container create failed: "+made.stderr.decode(errors="replace"))
            cid=made.stdout.decode(errors="replace").strip()
            if not re.fullmatch(r"[0-9a-f]{12,64}",cid): raise RuntimeError("Docker returned invalid container identifier")
            inspected=_run([executable,"inspect",cid],float(timeout_seconds))
            if inspected.returncode: raise RuntimeError("Docker inspect failed before worker start")
            try: payload=json.loads(inspected.stdout)
            except json.JSONDecodeError as exc: raise RuntimeError("Docker inspect returned invalid JSON") from exc
            evidence=verify_inspected_policy(payload,image=image,workspace=workspace,memory_bytes=memory_bytes,
                cpu_count=float(cpu_count),pids_limit=pids_limit,tmpfs_bytes=tmpfs_bytes,
                output_file_bytes=output_file_bytes,open_files=open_files)
            started_run=_run([executable,"start","--attach","--interactive",cid],float(timeout_seconds),request)
            stdout,stderr=started_run.stdout,started_run.stderr
            waited=_run([executable,"wait",cid],5.0)
            if waited.returncode: raise RuntimeError("Docker wait failed")
            try: rc=int(waited.stdout.decode().strip())
            except ValueError as exc: raise RuntimeError("Docker wait returned invalid exit code") from exc
            status="COMPLETED" if started_run.returncode == 0 and rc == 0 else "NONZERO_EXIT"
        except subprocess.TimeoutExpired as exc:
            stdout=exc.stdout or b""; stderr=exc.stderr or b""
            if isinstance(stdout,str): stdout=stdout.encode()
            if isinstance(stderr,str): stderr=stderr.encode()
            status="TIMED_OUT"
        except (RuntimeError,ValueError) as exc:
            status="POLICY_REJECTED" if "policy verification failed" in str(exc) else "RUNTIME_ERROR"
            stderr=str(exc).encode()
        finally:
            if cid:
                try: _run([executable,"rm","--force",cid],10.0)
                except (OSError,subprocess.TimeoutExpired): pass
    if status == "COMPLETED":
        try: candidate=json.loads(stdout.decode(errors="replace"))
        except json.JSONDecodeError: status="INVALID_OUTPUT"
        else:
            if not isinstance(candidate,dict) or candidate.get("schema") != "imia.independent-backend-result.v1": status="INVALID_OUTPUT"
            elif candidate.get("problem_digest") != _digest(problem): status,comparison,result="PROBLEM_DIGEST_MISMATCH","INCOMPARABLE",candidate
            elif not isinstance(candidate.get("result_projection"),dict) or _digest(candidate["result_projection"]) != candidate.get("result_digest"): status,result="RESULT_DIGEST_INVALID",candidate
            else:
                result=candidate
                comparison="MATCH" if candidate.get("result_digest")==primary_record.get("result_digest") else "DIVERGENCE"
    if status != "COMPLETED": comparison="INSUFFICIENT_EVIDENCE"
    return {**base,"status":status,"return_code":rc,"elapsed_seconds":time.time()-started,
        "stdout":stdout.decode(errors="replace"),"stderr":stderr.decode(errors="replace"),
        "stdout_digest":_digest_bytes(stdout),"stderr_digest":_digest_bytes(stderr),
        "result":result,"result_digest":result.get("result_digest") if result else None,
        "primary_result_digest":primary_record.get("result_digest"),"comparison_status":comparison,
        "runtime_policy_evidence":evidence,"runtime_policy_verified":bool(evidence and evidence.get("verified")),
        "cryptographic_attestation":False,"signature":None}
