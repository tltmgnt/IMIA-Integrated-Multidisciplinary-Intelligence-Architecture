"""Repository-root import contract for command-line pytest entry points."""

from __future__ import annotations

from importlib import import_module


def test_repository_tool_and_script_namespaces_are_importable():
    """The documented `pytest -q` workflow must resolve root-level namespaces."""
    assert callable(import_module("tools.m51_verify_artifacts").verify_generated_cycle)
    assert callable(import_module("scripts.validate_six_campaign_artifacts").validate_cycle)
