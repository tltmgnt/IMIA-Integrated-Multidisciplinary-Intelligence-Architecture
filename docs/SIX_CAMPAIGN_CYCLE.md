# M50: bounded six-campaign cycle

From an installed checkout (`pip install -e '.[dev]'`):

```bash
python -m imia.six_campaign_cycle --out research/cycles
pytest tests/test_six_campaign_cycle.py
```

Each invocation creates a new UUID directory. It writes results.json, six
per-track JSON dossiers, cross-problem.json and a SHA-256 manifest of those
eight files. Existing run directories are never overwritten. A failed write
may leave a partial directory; inspect the manifest before using it.

The cycle uses the existing Millennium registry and workspace dashboards,
runs six small domain-themed probes twice in the same process, and exercises
the existing bounded integer workflow and replay separately. The latter is
not a mathematical model of any Millennium problem. Probe checks are
limited invariants, not independent verification. No probe establishes the
canonical conjecture, and no proof, refutation, independent reproduction,
formal proof check or human review is performed. Assurance remains BLOCKED.

The cross-problem item is an untested engineering hypothesis, not a
mathematical discovery. The manifest detects changes only relative to a
trusted copy; it is not an authenticity signature. No PDF generation,
email delivery or autonomous proof search is implemented in this increment.
Run CI and review the mathematical scope before relying on outputs.

## Optional ResearchOS assurance

Install the separate ResearchOS / TECT package from
https://github.com/tltmgnt/ResearchOs in the same environment, then run:

```bash
python -m pip install 'git+https://github.com/tltmgnt/ResearchOs.git'
python -m imia.six_campaign_cycle --researchos --out research/cycles
python -m unittest discover -s tests -p 'test_researchos_assurance.py'
```

The optional adapter registers each bounded probe as a scoped claim and
records its local check as evidence. A passing check can reach SUPPORTED
only; it is not independent verification, formal proof or assurance.
The report retains the controller audit and the probe fingerprint. The
fingerprint detects a mismatch against the supplied digest, not authenticity.
No ResearchOS installation is required for the default cycle. The integration
tests are skipped if ResearchOS is absent; a skipped test is not validation.
Pin and review the ResearchOS revision before reproducible deployment.
