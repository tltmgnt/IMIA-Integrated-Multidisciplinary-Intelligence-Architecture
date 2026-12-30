# FI-004 — tampered approval signature adapter

This regression test exercises the production `ApprovalRegistry.consume()`
path after a signed approval record is modified in memory. It changes the
approver identity while retaining the original HMAC signature.

Expected behavior:
- consumption is denied with `APPROVAL_SIGNATURE_INVALID`;
- the approval remains `ISSUED`;
- no consumption event is appended.

Run:

```bash
python -m pytest tests/test_eventuality_runtime_fault_adapters.py -k fi004
```

Assurance boundary: this is an in-process mutation test of the registry's
signature-validation branch. It does not test key compromise, forged
authorization at the host identity provider, signature algorithm migration,
external persistence tampering, or distributed trust-root governance.
The test uses the registry's private in-memory record map as an adversarial
fixture; it does not claim a public mutation API exists.
