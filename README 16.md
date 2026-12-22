# TKI-Ω Phase 8: six-campaign adapter prototype

This standalone prototype copies the Phase 7 controller and reproduction policy and adds six generic campaign slots. It does NOT execute research campaigns, connect to GitHub, or implement the actual IMIA campaign interfaces. Slot names are placeholders pending inspection of the target repository.

Run `python -m unittest discover -v` in this directory (Python 3, standard library).

Use `dossier(controller, slot, claim, version, output_path)` after registering a claim and any reproduction records in the controller. It hashes the bytes of a nonempty output file and records a policy decision. `write_report(path, dossiers)` writes JSON with missing slots explicitly listed. The caller must supply actual outputs and verify their provenance; the adapter does not validate scientific content, execute experiments, authenticate identities, or bind the output to the claim. Reports are snapshots and may become stale. The underlying controller's task resolution is administrative; dependency propagation, TECT review, and automatic change detection are not integrated. Conflicting reproduction records are not adjudicated. No actual campaign runs or scientific results are included.

The eight tests use synthetic fixtures. The controller is not an authorization boundary. Integration with the real repository and CI remains pending.
