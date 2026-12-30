# IMIA 1.1: bounded agent runtime

The runtime is a provider-independent reference implementation. It executes a fixed sequence of research, representation, gap analysis, hypothesis and red-team proposal roles. The mock provider is a deterministic fixture, not a scientific model.

## Usage

```python
from imia.agent_runtime import MockProvider, run_research
result = run_research(MockProvider(), "Which observations are missing?")
print(result.to_json())
```

Providers implement generate(role, context) and return a JSON string with exactly statement and evidence_ids. The runtime rejects malformed outputs and unknown or duplicate evidence references. It stops on provider errors and returns partial results. A completed run means the sequence completed, not that any claim is true. All proposals remain PROPOSED. Evidence ID membership does not verify evidence content, authenticity or support.

## Multidisciplinary network

The eight-role network is implemented in `imia.agent_network.run_agent_network`. It specializes mathematics, physics, biology, chemistry, engineering, formal verification, experimentation and adversarial auditing, then registers proposals through the existing TECT-X `Controller`. See [Autonomous Research Agent Network](AUTONOMOUS_RESEARCH_AGENT_NETWORK.md) for the orchestration contract and limitations.

## Maturity and limitations

- Implemented: provider interface, fixed role orchestration, structured parsing, reference membership checks, partial failure reporting and JSON serialization.
- Implemented in the network increment: eight specialist contexts, sequential coordination, adversarial review input, and TECT-X proposal-only registration.
- Not implemented: scientific verification of generated claims, persistent network-level memory, authenticated agent identities, isolated workers, independent reproduction or external benchmarking.
- No network calls or model credentials are required for the mock provider.

Run `pytest` from the repository root. Passing tests do not establish scientific validity. Integrate the existing verification engine and add independently evaluated benchmarks before treating outputs as supported findings.
