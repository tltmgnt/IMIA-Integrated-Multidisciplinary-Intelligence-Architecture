# G6 candidate proof replay

Call replay_candidate with an accepted execution record, trusted source, project directory and reviewed specification. It runs a fresh candidate check, binds identity fields and compares reported axiom lines. A failed or timed-out replay is not consistent. The original record and replay are not authenticated by their hashes.

A second run on the same machine is not independent infrastructure. Use a separately controlled environment and independently verified toolchain for independent replay. Axiom report agreement is not proof of correspondence or mathematical validity. No claim is promoted. Only run trusted Lean source; execution is not sandboxed.
