# IMIA Ω∞ Assurance Orchestrator

The Rust-first assurance controller and operating model are implemented in [assurance/](../assurance/). It coordinates repository, clean-room, Lean, Rust, adversarial, differential, axiom-audit and governance gates against one exact Git commit.

The controller is deliberately fail-closed: stale evidence is rejected; missing gates remain pending; command failures prevent certification; independent gates require distinct agent identities; governance cannot be inferred from CI. See [assurance/README.md](../assurance/README.md) for build, configuration, execution, gate weights and limitations.

This v1 is orchestration infrastructure, not a claim that all target-repository agents or adversarial tests already exist. The sample TSV includes illustrative future test paths. Configure only commands that actually exist and have been reviewed. It does not autonomously edit or merge source code.
