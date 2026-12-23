import importlib.util
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("tic_test_evaluation_store",ROOT/"scripts"/"tic_test_evaluation_store.py")
MODULE=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MODULE)

def _store(tmp):
    key=Ed25519PrivateKey.generate()
    priv=tmp/"private.pem"; pub=tmp/"public.pem"
    priv.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
    return tmp/"registry.sqlite",priv,pub,key

def _insert(db,split,ledger,private):
    payload={"sequence":1,"split_id":split,"ledger_id":ledger,"ledger_sha256":"a"*64,
      "previous_entry_sha256":None,"registered_at":"2026-12-23T12:00:00Z","signer_id":"custodian"}
    entry=MODULE._sign_entry(payload,private)
    encoded=MODULE._canonical(entry).decode()
    digest=MODULE._digest(MODULE._canonical(entry))
    conn=MODULE._connect(db)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM registry_meta").fetchone() is None:
            conn.execute("INSERT INTO registry_meta VALUES(1,'test')")
        conn.execute("INSERT INTO evaluation_entries VALUES(1,?,?,?,?,?,?)",
          (split,ledger,"a"*64,None,encoded,digest))
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction: conn.execute("ROLLBACK")
        raise
    finally: conn.close()

def test_unique_split_constraint_is_atomic(tmp_path):
    db,priv,pub,key=_store(tmp_path)
    _insert(db,"split-A","ledger-1",key)
    with pytest.raises(sqlite3.IntegrityError):
        _insert(db,"split-A","ledger-2",key)

def test_unique_ledger_constraint(tmp_path):
    db,priv,pub,key=_store(tmp_path)
    _insert(db,"split-A","ledger-1",key)
    with pytest.raises(sqlite3.IntegrityError):
        _insert(db,"split-B","ledger-1",key)

def test_append_only_triggers_reject_update_delete(tmp_path):
    db,priv,pub,key=_store(tmp_path); _insert(db,"split-A","ledger-1",key)
    conn=sqlite3.connect(db)
    with pytest.raises(sqlite3.IntegrityError): conn.execute("UPDATE evaluation_entries SET split_id='other'")
    with pytest.raises(sqlite3.IntegrityError): conn.execute("DELETE FROM evaluation_entries")
    conn.close()

def test_verify_signed_store(tmp_path):
    db,priv,pub,key=_store(tmp_path); _insert(db,"split-A","ledger-1",key)
    result=MODULE.verify_store(db,pub,"test")
    assert result["validation_status"]=="valid"
    assert result["entry_count"]==1

def test_rejects_tampered_database_entry(tmp_path):
    db,priv,pub,key=_store(tmp_path); _insert(db,"split-A","ledger-1",key)
    conn=sqlite3.connect(db)
    conn.execute("PRAGMA recursive_triggers=OFF")
    conn.execute("DROP TRIGGER evaluation_entries_no_update")
    conn.execute("UPDATE evaluation_entries SET entry_json=replace(entry_json,'custodian','forged')")
    conn.commit(); conn.close()
    with pytest.raises(MODULE.StoreError,match="signature invalid|digest mismatch"): MODULE.verify_store(db,pub,"test")
