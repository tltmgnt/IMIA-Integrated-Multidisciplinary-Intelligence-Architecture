"""Pinned-host-key SSH dispatcher for W9.10 verifier-host stdio agents.

SSH transport is invoked with BatchMode and strict known-host verification.
The destination, identity, known_hosts file, and remote command are provisioned
locally; none are accepted from the coordinator challenge.
"""
from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path
from typing import Any, Callable


class SSHDispatchError(RuntimeError):
    """SSH transport or response validation failed."""


def ssh_dispatch(
    host: dict[str, Any],
    challenge: dict[str, Any],
    *,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    """Send one challenge over pinned SSH and parse one W9.10 JSON response.

    Required host fields: ssh_destination, identity_file, known_hosts_file,
    and remote_command (a nonempty argv list). Optional: ssh_binary,
    connect_timeout_seconds, command_timeout_seconds, max_response_bytes.
    The remote command is locally configured and shell-quoted as one SSH
    command string. No challenge field can alter the executable or SSH target.
    """
    if not isinstance(host, dict) or not isinstance(challenge, dict):
        raise SSHDispatchError("host and challenge must be objects")
    destination = host.get("ssh_destination")
    if not isinstance(destination, str) or not destination.strip() or destination.startswith("-"):
        raise SSHDispatchError("ssh_destination must be a nonempty SSH destination")
    command = host.get("remote_command")
    if not isinstance(command, (list, tuple)) or not command or any(
        not isinstance(part, str) or not part for part in command
    ):
        raise SSHDispatchError("remote_command must be a nonempty locally provisioned argv")
    identity = host.get("identity_file")
    known_hosts = host.get("known_hosts_file")
    if not isinstance(identity, str) or not Path(identity).is_file():
        raise SSHDispatchError("identity_file must reference an existing private-key file")
    if not isinstance(known_hosts, str) or not Path(known_hosts).is_file():
        raise SSHDispatchError("known_hosts_file must reference an existing pinned-hosts file")
    ssh_binary = host.get("ssh_binary", "ssh")
    if not isinstance(ssh_binary, str) or not ssh_binary:
        raise SSHDispatchError("ssh_binary must be a nonempty executable name")
    connect_timeout = host.get("connect_timeout_seconds", 10)
    command_timeout = host.get("command_timeout_seconds", 120)
    max_bytes = host.get("max_response_bytes", 1_048_576)
    if type(connect_timeout) is not int or not 1 <= connect_timeout <= 120:
        raise SSHDispatchError("connect_timeout_seconds must be from 1 through 120")
    if type(command_timeout) is not int or not 1 <= command_timeout <= 3600:
        raise SSHDispatchError("command_timeout_seconds must be from 1 through 3600")
    if type(max_bytes) is not int or not 1 <= max_bytes <= 16_777_216:
        raise SSHDispatchError("max_response_bytes must be from 1 through 16777216")

    remote = shlex.join(list(command))
    argv = [
        ssh_binary, "-T", "-F", "/dev/null",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={known_hosts}",
        "-o", "IdentitiesOnly=yes",
        "-o", "ForwardAgent=no",
        "-o", "ClearAllForwardings=yes",
        "-o", "RequestTTY=no",
        "-o", f"ConnectTimeout={connect_timeout}",
        "-i", identity, destination, remote,
    ]
    payload = json.dumps(
        {"challenge": challenge}, sort_keys=True, separators=(",", ":"), allow_nan=False
    ) + "\n"
    try:
        completed = runner(
            argv, input=payload, text=True, capture_output=True,
            timeout=command_timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SSHDispatchError("SSH verifier-host request timed out; challenge must not be retried") from exc
    except OSError as exc:
        raise SSHDispatchError(f"SSH process could not be started: {exc}") from exc

    stdout = completed.stdout if isinstance(completed.stdout, str) else ""
    if len(stdout.encode("utf-8")) > max_bytes:
        raise SSHDispatchError("SSH response exceeded configured byte limit")
    if completed.returncode != 0:
        stderr = completed.stderr if isinstance(completed.stderr, str) else ""
        raise SSHDispatchError(f"SSH verifier-host command failed with exit {completed.returncode}: {stderr[:2000]}")
    try:
        response = json.loads(stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        raise SSHDispatchError("SSH verifier-host response is not valid JSON") from exc
    if not isinstance(response, dict):
        raise SSHDispatchError("SSH verifier-host response must be a JSON object")
    if response.get("status") != "HOST_RESPONSE_READY":
        raise SSHDispatchError("SSH verifier-host returned a non-ready response")
    return response
