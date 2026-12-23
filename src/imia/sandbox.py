"""Portable policy model for bounded worker resource limits.

Limits are enforced inside the worker on POSIX systems. This is not an OS
sandbox: filesystem and network access are not isolated by this module.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ExecutionLimits:
    cpu_seconds: int = 10
    memory_bytes: int = 1_073_741_824
    output_file_bytes: int = 1_048_576
    open_files: int = 64

    def validate(self) -> None:
        values = asdict(self)
        for name, value in values.items():
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if self.memory_bytes < 67_108_864:
            raise ValueError("memory_bytes must be at least 67108864")

    def to_dict(self) -> dict[str, int]:
        self.validate()
        return asdict(self)
