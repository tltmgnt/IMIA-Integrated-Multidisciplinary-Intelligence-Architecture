"""Source-linked draft lemmas. Provenance is not mathematical verification."""
import hashlib
import json


def candidate_id(problem_id, statement):
    return "lemma-" + hashlib.sha256((problem_id + "\0" + statement.strip()).encode()).hexdigest()


def build_catalog(entries, sources):
    """Validate links against a caller-supplied problem-to-source digest map."""
    seen = set()
    rows = []
    for entry in entries:
        pid = entry["problem_id"]
        statement = entry["statement"].strip()
        if not statement or pid not in sources:
            raise ValueError("missing statement or unknown problem")
        digest = sources[pid]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid source digest")
        if entry["source_sha256"] != digest:
            raise ValueError("source digest mismatch")
        cid = candidate_id(pid, statement)
        if cid in seen:
            raise ValueError("duplicate candidate")
        seen.add(cid)
        for key in ("assumptions", "obligations"):
            values = entry[key]
            if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError("nonempty " + key + " required")
        rows.append({"candidate_id": cid, "problem_id": pid,
                     "statement": statement, "source_sha256": digest,
                     "source_locator": entry["source_locator"],
                     "assumptions": list(entry["assumptions"]),
                     "obligations": list(entry["obligations"]),
                     "status": "PROPOSED", "source_review": "NOT_ASSESSED",
                     "proof_validity": "NOT_ASSESSED"})
        if not isinstance(entry["source_locator"], str) or not entry["source_locator"].strip():
            raise ValueError("source locator required")
    return {"schema": "imia.source-lemma-catalog.v1",
            "candidates": sorted(rows, key=lambda x: x["candidate_id"])}


def serialize_catalog(catalog):
    return json.dumps(catalog, sort_keys=True, indent=2, allow_nan=False) + "\n"
