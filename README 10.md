# TKI-Ω Phase 2
Standalone Python 3.10+ SQLite prototype. Run `python -m unittest discover -v` from this directory.

Provides append-only application-level event history, bitemporal replay, dependency impact traversal and JSON-serializable export. Each new version replaces the entire claim at its recorded time; intervals are half-open. Caller supplies recorded timestamps: this is not a tamper-proof audit log. No authentication, automatic contradiction detection, independent evidence verification, TECT authorization, or IMIA integration yet. Evidence identifiers are references only. Not a complete implementation of Phase 2.

Integrate by importing Store and adapting existing IMIA claim identifiers and timestamps. Preserve the original prototype until compatibility tests pass. No repository changes or CI runs are implied.
