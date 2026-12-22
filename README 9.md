# TKI-Ω temporal knowledge prototype

Standalone Python 3.10+ module for integration into IMIA. No external dependencies.
Run `python -m unittest discover -s tests` from this directory.

Claims are append-only records with valid-time intervals and recorded timestamps.
Replay selects records known by a cutoff and applicable at a valid time. Revision
impact is a dependency traversal, not automatic invalidation. This prototype
does not implement independent evidence verification or a production database.
See INTEGRATION.md for integration and limitations.
