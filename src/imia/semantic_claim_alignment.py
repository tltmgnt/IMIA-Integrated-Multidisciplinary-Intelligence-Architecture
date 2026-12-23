"""Conservative semantic alignment using explicit ontology and unit registries.

No embedding model or automatic ontology discovery is used. Alias mappings are
reviewable registry assertions; ambiguous aliases remain unresolved.
"""
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


class SemanticAlignmentError(ValueError):
    """Invalid ontology, claim, or normalization input."""


GENESIS = "0" * 64

# Canonical base-unit conversion: value_in_base = value * factor + offset.
# Units are intentionally explicit and limited; unknown units are never guessed.
UNIT_REGISTRY = {
    "kg": ("mass", "kg", "1", "0"), "g": ("mass", "kg", "0.001", "0"),
    "mg": ("mass", "kg", "0.000001", "0"), "ug": ("mass", "kg", "0.000000001", "0"),
    "m": ("length", "m", "1", "0"), "cm": ("length", "m", "0.01", "0"),
    "mm": ("length", "m", "0.001", "0"), "km": ("length", "m", "1000", "0"),
    "s": ("time", "s", "1", "0"), "min": ("time", "s", "60", "0"),
    "h": ("time", "s", "3600", "0"),
    "K": ("temperature", "K", "1", "0"),
    "degC": ("temperature", "K", "1", "273.15"),
    "Pa": ("pressure", "Pa", "1", "0"), "kPa": ("pressure", "Pa", "1000", "0"),
    "bar": ("pressure", "Pa", "100000", "0"),
    "L": ("volume", "L", "1", "0"), "mL": ("volume", "L", "0.001", "0"),
}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise SemanticAlignmentError("values must be finite JSON-compatible data")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise SemanticAlignmentError(field + " must be non-empty text")
    return value.strip()


def _label_key(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


def _decimal(value, field):
    if isinstance(value, bool):
        raise SemanticAlignmentError(field + " must be numeric")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise SemanticAlignmentError(field + " must be numeric")
    if not result.is_finite():
        raise SemanticAlignmentError(field + " must be finite")
    return result


class SemanticClaimAlignmentEngine:
    """Normalize terms and units against caller-maintained, versioned registries."""

    GENESIS = GENESIS

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS semantic_alignment_reports(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT UNIQUE NOT NULL,
          report_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS semantic_alignment_no_update
        BEFORE UPDATE ON semantic_alignment_reports BEGIN SELECT RAISE(ABORT,'append-only semantic ledger'); END;
        CREATE TRIGGER IF NOT EXISTS semantic_alignment_no_delete
        BEFORE DELETE ON semantic_alignment_reports BEGIN SELECT RAISE(ABORT,'append-only semantic ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _build_ontology(concepts):
        if not isinstance(concepts, list) or not concepts:
            raise SemanticAlignmentError("ontology_concepts must be a non-empty list")
        aliases, clean, seen = {}, [], set()
        for item in concepts:
            if not isinstance(item, dict):
                raise SemanticAlignmentError("each ontology concept must be an object")
            cid = _text(item.get("concept_id"), "concept_id")
            if cid in seen:
                raise SemanticAlignmentError("duplicate concept_id: " + cid)
            seen.add(cid)
            preferred = _text(item.get("preferred_label"), "preferred_label")
            alt = item.get("aliases", [])
            if not isinstance(alt, list) or any(not isinstance(x, str) or not x.strip() for x in alt):
                raise SemanticAlignmentError("aliases must be a list of non-empty strings")
            alternate_labels = sorted(set(x.strip() for x in alt if _label_key(x) != _label_key(preferred)))
            labels = [preferred] + alternate_labels
            concept = {"concept_id":cid,"preferred_label":preferred,
                       "aliases":alternate_labels,
                       "domain":str(item.get("domain") or "unspecified").strip() or "unspecified"}
            clean.append(concept)
            for label in labels:
                key = _label_key(label)
                if not key:
                    raise SemanticAlignmentError("ontology labels must contain alphanumeric characters")
                aliases.setdefault(key, set()).add(cid)
        return clean, aliases

    @staticmethod
    def _normalize_term(term, aliases, concept_by_id):
        original = _text(term, "claim term")
        key = _label_key(original)
        matches = sorted(aliases.get(key, set()))
        if len(matches) == 1:
            concept = concept_by_id[matches[0]]
            return {"original_term":original,"normalized_concept_id":concept["concept_id"],
                    "preferred_label":concept["preferred_label"],"mapping_status":"MAPPED_EXACT_ALIAS"}
        if len(matches) > 1:
            return {"original_term":original,"normalized_concept_id":None,
                    "preferred_label":None,"candidate_concept_ids":matches,
                    "mapping_status":"AMBIGUOUS_ALIAS"}
        return {"original_term":original,"normalized_concept_id":None,
                "preferred_label":None,"mapping_status":"UNMAPPED"}

    @staticmethod
    def _normalize_quantity(quantity):
        if quantity is None:
            return {"provided":False,"original_value":None,"original_unit":None,
                    "dimension":None,"base_unit":None,"base_value":None,
                    "mapping_status":"NOT_PROVIDED"}
        if not isinstance(quantity, dict):
            raise SemanticAlignmentError("quantity must be an object")
        value = _decimal(quantity.get("value"), "quantity.value")
        unit = _text(quantity.get("unit"), "quantity.unit")
        spec = UNIT_REGISTRY.get(unit)
        if spec is None:
            return {"provided":True,"original_value":str(value),"original_unit":unit,
                    "dimension":None,"base_unit":None,"base_value":None,
                    "mapping_status":"UNKNOWN_UNIT"}
        dimension, base, factor, offset = spec
        converted = value * Decimal(factor) + Decimal(offset)
        return {"provided":True,"original_value":str(value),"original_unit":unit,
                "dimension":dimension,"base_unit":base,
                "base_value":format(converted.normalize(), "f"),
                "mapping_status":"NORMALIZED_TO_BASE_UNIT"}

    def align(self, *, alignment_id, ontology_concepts, claims,
              ontology_version, now=None):
        alignment_id = _text(alignment_id, "alignment_id")
        ontology_version = _text(ontology_version, "ontology_version")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise SemanticAlignmentError("now must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        concepts, aliases = self._build_ontology(ontology_concepts)
        concept_by_id = {c["concept_id"]:c for c in concepts}
        if not isinstance(claims, list):
            raise SemanticAlignmentError("claims must be a list")
        normalized, seen = [], set()
        for claim in claims:
            if not isinstance(claim, dict):
                raise SemanticAlignmentError("each claim must be an object")
            claim_id = _text(claim.get("claim_id"), "claim_id")
            if claim_id in seen:
                raise SemanticAlignmentError("duplicate claim_id: " + claim_id)
            seen.add(claim_id)
            subject = self._normalize_term(claim.get("subject"), aliases, concept_by_id)
            predicate = self._normalize_term(claim.get("predicate"), aliases, concept_by_id)
            obj = self._normalize_term(claim.get("object"), aliases, concept_by_id)
            scope = _text(claim.get("scope", "unspecified"), "claim.scope")
            quantity = self._normalize_quantity(claim.get("quantity"))
            all_mapped = all(x["mapping_status"] == "MAPPED_EXACT_ALIAS"
                             for x in (subject, predicate, obj))
            normalized.append({"claim_id":claim_id,"source_id":_text(claim.get("source_id"), "source_id"),
                "original_proposition":{"subject":subject["original_term"],
                    "predicate":predicate["original_term"],"object":obj["original_term"],
                    "scope":scope,"quantity":quantity["original_value"],
                    "unit":quantity["original_unit"]},
                "normalized_terms":{"subject":subject,"predicate":predicate,"object":obj},
                "normalized_proposition_key":(
                    subject["normalized_concept_id"],predicate["normalized_concept_id"],
                    obj["normalized_concept_id"],_label_key(scope)) if all_mapped else None,
                "scope":{"original":scope,"normalized_exact_label":_label_key(scope),
                         "scope_equivalence_verified":False},
                "quantity":quantity,
                "alignment_status":"NORMALIZED_CANDIDATE" if all_mapped else
                    "AMBIGUOUS_TERMS_REQUIRE_REVIEW" if any(
                        x["mapping_status"]=="AMBIGUOUS_ALIAS" for x in (subject,predicate,obj))
                    else "UNMAPPED_TERMS_REQUIRE_REVIEW",
                "source_claim_digest":_digest(claim)})
        groups = {}
        for claim in normalized:
            key = claim["normalized_proposition_key"]
            if key is not None:
                groups.setdefault(key, []).append(claim)
        alignments = []
        for key, members in sorted(groups.items(), key=lambda item: str(item[0])):
            quantities = [m["quantity"] for m in members if m["quantity"]["provided"]]
            dimensions = {q["dimension"] for q in quantities if q["dimension"]}
            unknown_units = [q for q in quantities if q["mapping_status"]=="UNKNOWN_UNIT"]
            comparable = not unknown_units and len(dimensions) <= 1
            values = {q["base_value"] for q in quantities if q["base_value"] is not None}
            if len(values) > 1:
                quantity_status = "NORMALIZED_VALUES_DIFFER"
            elif unknown_units:
                quantity_status = "UNKNOWN_UNIT_REQUIRES_REVIEW"
            elif len(dimensions) > 1:
                quantity_status = "INCOMPATIBLE_DIMENSIONS"
            elif quantities:
                quantity_status = "UNIT_NORMALIZED_VALUES_MATCH"
            else:
                quantity_status = "NO_QUANTITY_COMPARISON"
            alignments.append({"normalized_proposition_key":list(key),
                "claim_ids":[m["claim_id"] for m in members],
                "original_propositions":[m["original_proposition"] for m in members],
                "quantity_comparison":{"comparable_dimension":comparable,
                    "status":quantity_status,"base_values":sorted(values)},
                "semantic_equivalence_status":"CANDIDATE_EQUIVALENCE_REQUIRES_SCOPE_AND_EXPERT_REVIEW",
                "scope_equivalence_verified":False})
        report = {"schema":"imia.semantic-claim-alignment/1.0",
            "report_id":str(uuid.uuid4()),"alignment_id":alignment_id,
            "ontology_version":ontology_version,"created_at":created,
            "input_counts":{"ontology_concepts":len(concepts),"claims":len(normalized),
                "mapped_claims":sum(1 for c in normalized if c["normalized_proposition_key"] is not None),
                "unresolved_claims":sum(1 for c in normalized if c["normalized_proposition_key"] is None),
                "candidate_alignment_groups":len(alignments)},
            "ontology_concepts":concepts,"normalized_claims":normalized,
            "candidate_alignments":alignments,
            "governance":{"ontology_registry_supplied_by_caller":True,
                "mapping_provenance_preserved":True,"original_terms_preserved":True,
                "semantic_equivalence_verified":False,"scope_equivalence_verified":False,
                "scientific_truth_adjudicated":False,"claim_or_evidence_state_changed":False,
                "human_review_required":True},
            "epistemic_limits":[
                "Mappings use only explicit preferred labels and aliases in the supplied ontology version; no embeddings, LLM extraction, or automatic ontology discovery is performed.",
                "An exact alias match is a registry lookup, not proof that two source authors intended the same concept.",
                "Ambiguous and unmapped terms remain unresolved; the engine does not guess.",
                "Scope labels are normalized text only and are never treated as scientifically equivalent without review.",
                "Unit conversion is limited to the explicit built-in registry; unknown units remain unconverted.",
                "Equal normalized propositions are candidate alignments, not verified semantic equivalence, causal equivalence, or evidence agreement.",
                "Quantity values are compared only after conversion to a shared registered dimension and base unit; differing quantities remain visible.",
                "Ontology completeness, version governance, and source claim accuracy remain external responsibilities."]}
        previous_row = self.db.execute("SELECT record_hash FROM semantic_alignment_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else GENESIS
        record_hash = _digest({"report":report,"previous_hash":previous})
        with self.db:
            self.db.execute("INSERT INTO semantic_alignment_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (report["report_id"],_canonical(report),previous,record_hash,created))
        return {**report,"previous_hash":previous,"record_hash":record_hash}

    def verify_ledger(self):
        previous, checked = GENESIS, 0
        for raw, prev, stored in self.db.execute("SELECT report_json,previous_hash,record_hash FROM semantic_alignment_reports ORDER BY seq"):
            if prev != previous or _digest({"report":json.loads(raw),"previous_hash":prev}) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked + 1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
