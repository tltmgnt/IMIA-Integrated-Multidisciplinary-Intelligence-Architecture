# TKI-Ω Phase 7: acceptance controller prototype

Standalone Python 3.9+ SQLite controller, using the Phase 6 reproduction policy.
Run `python -m unittest discover -v` from this directory. No dependencies.

Register immutable claim versions with Controller.register, record reproduction
attestations with reproduce, queue unresolved tasks with queue, and evaluate
with accept. The decision and its reasons are persisted. accepted_now recomputes
policy against current stored records rather than trusting a historical decision.

This is a local prototype, not an integration with the IMIA repository. It has
no six-campaign adapters, temporal graph propagation, authentication, automatic
change detection, TECT review integration or artifact verification. Task creation
and resolution are trusted administrative operations; resolution is not evidence
of a fresh review. Claim versions are immutable through this API, but direct DB
access can bypass it. Policy evaluates supplied attestations, not scientific truth;
failed reproductions are not adjudicated. The caller must enforce acceptance at
use time; accepted_now is not an atomic authorization for external actions.
Synthetic tests do not establish scientific reproduction. No GitHub CI run.
