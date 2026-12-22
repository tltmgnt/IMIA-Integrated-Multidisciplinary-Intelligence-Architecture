# Verification evidence policy

The policy gate compares declared provenance with caller-supplied toolchain, dependency digest, environment and assumption allowlists. It traverses declared assumption dependencies, rejecting missing nodes, cycles, duplicate identities and untrusted reachable assumptions.

The caller must obtain the policy from a trusted source. This is a metadata policy check, not authenticated execution. It does not establish that the graph is complete, that the assumptions are true, that a runner is independent, or that a proof is valid. Unreachable assumptions are not trusted or used to justify a claim. The graph and roots must ultimately be extracted from the checked proof and bound to the execution artifact.

Next: authenticate execution attestations, bind the proof's actual assumption closure to the report and integrate with the G6 replay gate. No claim status is promoted by this module.
