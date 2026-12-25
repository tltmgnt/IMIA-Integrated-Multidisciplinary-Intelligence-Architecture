#!/usr/bin/env python3
"""Transactional SQLite registry for verified TIC held-out evaluation ledgers.

SQLite BEGIN IMMEDIATE plus UNIQUE(split_id) serializes writers using the same
database. Deploy on a supported local filesystem; do not treat a copied DB,
network-filesystem replica, or independent database as globally authoritative.
"""
from __future__ import annotations
import argparse, base64, hashlib, importlib.util, json, sqlite3, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERIFY_SCRIPT=ROOT/"scripts"/"tic_test_evaluation.py"
SPEC=importlib.util.spec_from_file_location("tic_test_evaluation",VERIFY_SCRIPT)
LEDGER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LEDGER)

class StoreError(ValueError):
    """Transactional registry error."""

def _canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def _digest(raw):
    return hashlib.sha256(raw).hexdigest()

def _connect(path):
    db=sqlite3.connect(str(path),timeout=30,isolation_level=None)
    db.execute("PRAGMA busy_timeout=30000")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    # Multiple first-time callers can race while SQLite changes the database
    # journal mode.  busy_timeout does not reliably cover this PRAGMA, so retry
    # only the transient SQLITE_BUSY/LOCKED case within a bounded deadline.
    deadline=time.monotonic()+30
    while True:
        try:
            db.execute("PRAGMA journal_mode=WAL")
            break
        except sqlite3.OperationalError as exc:
            if not any(token in str(exc).lower() for token in ("locked","busy")) or time.monotonic()>=deadline:
                db.close()
                raise
            time.sleep(0.01)
    db.executescript("""
      CREATE TABLE IF NOT EXISTS registry_meta (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        registry_id TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS evaluation_entries (
        sequence INTEGER PRIMARY KEY CHECK(sequence>0),
        split_id TEXT NOT NULL UNIQUE,
        ledger_id TEXT NOT NULL UNIQUE,
        ledger_sha256 TEXT NOT NULL CHECK(length(ledger_sha256)=64),
        previous_entry_sha256 TEXT,
        entry_json TEXT NOT NULL,
        entry_sha256 TEXT NOT NULL UNIQUE CHECK(length(entry_sha256)=64)
      );
      CREATE TRIGGER IF NOT EXISTS registry_meta_no_update
      BEFORE UPDATE ON registry_meta BEGIN
        SELECT RAISE(ABORT,'registry identity is immutable');
      END;
      CREATE TRIGGER IF NOT EXISTS registry_meta_no_delete
      BEFORE DELETE ON registry_meta BEGIN
        SELECT RAISE(ABORT,'registry identity is immutable');
      END;
      CREATE TRIGGER IF NOT EXISTS evaluation_entries_no_update
      BEFORE UPDATE ON evaluation_entries BEGIN
        SELECT RAISE(ABORT,'evaluation registry is append-only');
      END;
      CREATE TRIGGER IF NOT EXISTS evaluation_entries_no_delete
      BEFORE DELETE ON evaluation_entries BEGIN
        SELECT RAISE(ABORT,'evaluation registry is append-only');
      END;
    """)
    return db

def _sign_entry(payload, private_key):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if not isinstance(private_key,Ed25519PrivateKey):
        raise StoreError("registry signing key must be Ed25519")
    signed=dict(payload)
    signed["signature"]=base64.b64encode(private_key.sign(_canonical(payload))).decode("ascii")
    return signed

def register_verified_ledger(
    database_path, ledger_path, ledger_custodian_public_key_path, ledger_evaluator_public_key_path, split_manifest_path,
    test_inventory_path, candidate_path, report_artifact_path,
    registry_private_key_path, signer_id, registry_id="tic-heldout-main",
):
    """Validate the evaluation ledger, then atomically register its split once."""
    if not isinstance(registry_id, str) or not registry_id.strip():
        raise StoreError("registry ID must be a nonempty string")
    if not isinstance(signer_id, str) or not signer_id.strip():
        raise StoreError("signer ID must be a nonempty string")
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    verification=LEDGER.validate_test_evaluation_ledger(
        ledger_path,ledger_custodian_public_key_path,ledger_evaluator_public_key_path,split_manifest_path,test_inventory_path,
        candidate_path,report_artifact_path)
    ledger_raw=Path(ledger_path).read_bytes()
    ledger=json.loads(ledger_raw.decode("utf-8"))
    try:
        private=serialization.load_pem_private_key(Path(registry_private_key_path).read_bytes(),password=None)
    except (OSError,ValueError,TypeError) as exc:
        raise StoreError(f"cannot load registry private key: {exc}") from exc
    if not isinstance(private,Ed25519PrivateKey):
        raise StoreError("registry signing key must be Ed25519")
    db=_connect(database_path)
    try:
        db.execute("BEGIN IMMEDIATE")
        meta=db.execute("SELECT registry_id FROM registry_meta WHERE singleton=1").fetchone()
        if meta is None:
            db.execute("INSERT INTO registry_meta(singleton,registry_id) VALUES(1,?)",(registry_id,))
        elif meta[0]!=registry_id:
            raise StoreError("database registry ID does not match requested registry ID")
        row=db.execute("SELECT sequence,entry_sha256 FROM evaluation_entries ORDER BY sequence DESC LIMIT 1").fetchone()
        sequence=1 if row is None else row[0]+1
        previous=None if row is None else row[1]
        payload={
            "registry_id":registry_id,"sequence":sequence,"split_id":verification["split_id"],
            "ledger_id":ledger["ledger_id"],"ledger_sha256":_digest(ledger_raw),
            "previous_entry_sha256":previous,
            "registered_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
            "signer_id":signer_id,
        }
        entry=_sign_entry(payload,private)
        encoded=_canonical(entry).decode("utf-8")
        entry_hash=_digest(_canonical(entry))
        db.execute(
            "INSERT INTO evaluation_entries(sequence,split_id,ledger_id,ledger_sha256,previous_entry_sha256,entry_json,entry_sha256) VALUES(?,?,?,?,?,?,?)",
            (sequence,payload["split_id"],payload["ledger_id"],payload["ledger_sha256"],previous,encoded,entry_hash))
        db.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        db.execute("ROLLBACK")
        raise StoreError(f"split or ledger already registered: {exc}") from exc
    except Exception:
        if db.in_transaction: db.execute("ROLLBACK")
        raise
    finally:
        db.close()
    return {"registration_status":"registered","registry_id":registry_id,
            "sequence":sequence,"split_id":payload["split_id"],"ledger_id":payload["ledger_id"],
            "entry_sha256":entry_hash,"ledger_validation_status":"valid",
            "atomic_unique_split_constraint":True,
            "limitations":["Uniqueness is enforced only among writers using this same SQLite database file.",
            "Deploy with controlled filesystem permissions, backups, and a single authoritative database; copied databases can fork history.",
            "SQLite database integrity and signing-key custody require operational controls."]}

def verify_store(database_path,trusted_public_key_path,registry_id="tic-heldout-main"):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    try:
        key=serialization.load_pem_public_key(Path(trusted_public_key_path).read_bytes())
    except (OSError,ValueError,TypeError) as exc:
        raise StoreError(f"cannot load trusted public key: {exc}") from exc
    if not isinstance(key,Ed25519PublicKey): raise StoreError("trusted public key must be Ed25519")
    db=_connect(database_path)
    try:
        meta=db.execute("SELECT registry_id FROM registry_meta WHERE singleton=1").fetchone()
        if meta is None or meta[0]!=registry_id: raise StoreError("registry identity missing or mismatched")
        rows=db.execute("SELECT sequence,split_id,ledger_id,ledger_sha256,previous_entry_sha256,entry_json,entry_sha256 FROM evaluation_entries ORDER BY sequence").fetchall()
        previous=None; splits=set(); ledgers=set()
        for expected,row in enumerate(rows,1):
            seq,split_id,ledger_id,ledger_hash,prev,encoded,stored_hash=row
            if seq!=expected or prev!=previous: raise StoreError("registry sequence or hash chain invalid")
            entry=json.loads(encoded)
            payload={k:v for k,v in entry.items() if k!="signature"}
            try: key.verify(base64.b64decode(entry["signature"],validate=True),_canonical(payload))
            except (ValueError,TypeError,InvalidSignature) as exc: raise StoreError("registry entry signature invalid") from exc
            digest=_digest(_canonical(entry))
            if digest!=stored_hash: raise StoreError("stored registry entry digest mismatch")
            if split_id in splits or ledger_id in ledgers: raise StoreError("duplicate split or ledger registration")
            if (entry.get("registry_id")!=registry_id or entry["sequence"]!=seq or entry["previous_entry_sha256"]!=prev
                or entry["split_id"]!=split_id or entry["ledger_id"]!=ledger_id
                or entry["ledger_sha256"]!=ledger_hash):
                raise StoreError("signed entry registry identity or columns do not match trusted registry")
            splits.add(split_id); ledgers.add(ledger_id); previous=digest
        return {"validation_status":"valid","registry_id":registry_id,"registry_identity_cryptographically_bound":True,"entry_count":len(rows),
                "unique_split_count":len(splits),"unique_ledger_count":len(ledgers),
                "last_entry_sha256":previous,"atomic_unique_split_constraint":True,
                "global_uniqueness_beyond_this_database":False}
    finally: db.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    reg=sub.add_parser("register")
    for name in ("database","ledger","ledger-custodian-public-key","ledger-evaluator-public-key","split-manifest","test-inventory","candidate","report-artifact","registry-private-key"):
        reg.add_argument("--"+name,required=True,type=Path)
    reg.add_argument("--signer-id",required=True); reg.add_argument("--registry-id",default="tic-heldout-main")
    ver=sub.add_parser("verify")
    ver.add_argument("--database",required=True,type=Path); ver.add_argument("--trusted-public-key",required=True,type=Path)
    ver.add_argument("--registry-id",default="tic-heldout-main")
    a=p.parse_args(argv)
    try:
        if a.command=="register":
            result=register_verified_ledger(a.database,a.ledger,a.ledger_custodian_public_key,a.ledger_evaluator_public_key,a.split_manifest,
              a.test_inventory,a.candidate,a.report_artifact,a.registry_private_key,a.signer_id,a.registry_id)
        else: result=verify_store(a.database,a.trusted_public_key,a.registry_id)
    except (StoreError,LEDGER.EvaluationLedgerError,OSError,ValueError) as exc:
        print(f"tic evaluation store: error: {exc}",file=sys.stderr); return 2
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)); return 0

if __name__=="__main__": raise SystemExit(main())
