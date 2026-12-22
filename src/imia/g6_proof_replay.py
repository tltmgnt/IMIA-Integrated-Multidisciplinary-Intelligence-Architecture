"""Replay a trusted reviewed candidate; compare evidence without promoting claims."""
from imia.g6_candidate_execution import execute_candidate, verify_candidate_record


def replay_candidate(original: dict, source_path, *, project_dir,
                     reviewed_specification, timeout_seconds: int = 120) -> dict:
    """Run a fresh Lean check. The caller must trust the source and toolchain.

    This is a second execution, not proof of independent infrastructure or
    authentication of the original record.
    """
    if not verify_candidate_record(original)["matches"]:
        raise ValueError("original execution digest mismatch")
    p = original["payload"]
    if p["status"] != "LEAN_ACCEPTED":
        raise ValueError("original execution must be accepted")
    replay = execute_candidate(p["candidate_id"], source_path,
        project_dir=project_dir, reviewed_specification=reviewed_specification,
        timeout_seconds=timeout_seconds)
    if not verify_candidate_record(replay)["matches"]:
        raise ValueError("replay execution digest mismatch")
    q = replay["payload"]
    fields = ("candidate_id", "specification_id", "target_claim_id",
              "theorem_name", "proposition", "source_path", "source_sha256")
    mismatches = [key for key in fields if p.get(key) != q.get(key)]
    if mismatches:
        raise ValueError("replay identity mismatch: " + ", ".join(mismatches))
    original_axioms = p.get("tool_output", {}).get("axiom_report_line")
    replay_axioms = q.get("tool_output", {}).get("axiom_report_line")
    consistent = (q["status"] == "LEAN_ACCEPTED" and q.get("return_code") == 0
                  and bool(original_axioms) and original_axioms == replay_axioms)
    return {"original_sha256": original["sha256"], "replay": replay,
            "replay_consistent": consistent, "claim_promoted": False,
            "limitations": ["Same environment may be used; independence is not established.",
                            "Record integrity is not authentication.",
                            "Axiom report agreement is not semantic correspondence."]}
