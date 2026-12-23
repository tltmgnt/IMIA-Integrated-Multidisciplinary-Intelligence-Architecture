"""M45: reviewed, explicit lemma composition and root artifact binding."""
from hashlib import sha256
import json
import re
from typing import Mapping

from imia.formal_proof_construction import construct_and_verify_candidate


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def compose_term(*, execution, lemmas, root_term):
    """Bind caller-supplied local lemma terms to accepted M44 evidence.

    Lemmas are ordered dictionaries with goal_id, name, proposition, proof_term.
    The generated term is checked by Lean as part of the root, not by this function.
    """
    if not isinstance(execution, Mapping):
        raise ValueError("execution required")
    body = dict(execution)
    digest = body.pop("execution_sha256", None)
    if not digest or digest != _hash(body):
        raise ValueError("execution digest mismatch")
    if not isinstance(lemmas, list) or not 1 <= len(lemmas) <= 100:
        raise ValueError("provide 1..100 lemmas")
    if not isinstance(root_term, str) or not root_term.strip():
        raise ValueError("root term required")
    rows = {r["goal_id"]: r for r in execution["results"]}
    if len(rows) != len(execution["results"]):
        raise ValueError("duplicate execution goals")
    seen, names, lines, bindings = set(), set(), [], []
    for lemma in lemmas:
        key, name = lemma["goal_id"], lemma["name"]
        prop, term = lemma["proposition"], lemma["proof_term"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-zA-Z0-9_]*", name):
            raise ValueError("invalid local lemma name")
        if key in seen or name in names or key == execution["root_goal_id"]:
            raise ValueError("duplicate lemma or root used as lemma")
        if not isinstance(prop, str) or not prop.strip() or not isinstance(term, str) or not term.strip():
            raise ValueError("lemma proposition and proof term required")
        row = rows.get(key, {})
        evidence = execution["accepted_evidence"].get(key)
        if (row.get("status") != "CANDIDATE_ACCEPTED_BY_LEAN"
                or not evidence or row.get("search", {}).get("search_evidence_sha256") != evidence
                or row.get("proposition_sha256") != sha256(prop.encode()).hexdigest()):
            raise ValueError("lemma lacks matching accepted search evidence")
        if any(dep not in seen for dep in row.get("depends_on", [])):
            raise ValueError("lemmas must include prerequisites in dependency order")
        seen.add(key)
        names.add(name)
        lines.append(f"  have {name} : {prop} := {term}")
        bindings.append({"goal_id": key, "name": name, "proposition_sha256": row["proposition_sha256"],
                         "search_evidence_sha256": evidence, "term_sha256": sha256(term.encode()).hexdigest()})
    root = rows.get(execution["root_goal_id"], {})
    if not set(root.get("depends_on", [])).issubset(seen):
        raise ValueError("missing root dependencies")
    if not root:
        raise ValueError("root execution row missing")
    return {"proof_term": "by\n" + "\n".join(lines) + "\n  exact " + root_term,
            "bindings": bindings, "execution_sha256": digest,
            "root_proposition_sha256": root["proposition_sha256"]}


def verify_composition(*, execution, lemmas, root_term, candidate, theorem_name,
                       lean_proposition, reviewed_specification, project_dir,
                       artifact_relative_path, imports=("Mathlib",), timeout_seconds=120):
    """Verify exact composed root via M41; caller supplies a reviewed source hash."""
    composition = compose_term(execution=execution, lemmas=lemmas, root_term=root_term)
    if sha256(lean_proposition.encode()).hexdigest() != composition["root_proposition_sha256"]:
        raise ValueError("root proposition mismatch")
    result = construct_and_verify_candidate(
        candidate=candidate, theorem_name=theorem_name, lean_proposition=lean_proposition,
        proof_term=composition["proof_term"], reviewed_specification=reviewed_specification,
        project_dir=project_dir, artifact_relative_path=artifact_relative_path,
        imports=imports, timeout_seconds=timeout_seconds)
    payload = {"schema": "imia.verified-lemma-composition/1.0", "composition": composition,
               "root_verification": result, "independent_reproduction_completed": False,
               "claim_promoted": False, "human_review_required": True}
    payload["composition_sha256"] = _hash(payload)
    return payload
