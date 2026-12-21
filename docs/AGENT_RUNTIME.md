# IMIA 1.1: bounded agent runtime

The runtime is a provider-independent reference implementation. It executes a fixed sequence of research, representation, gap analysis, hypothesis and red-team proposal roles. The mock provider is a deterministic fixture, not a scientific model.

## Usage

```python
from imia.agent_runtime import MockProvider, run_research
result = run_research(MockProvider(), "Which observations are missing?")
print(result.to_json())
```

Providers implement generate(role, context) and return a JSON string with exactly statement and evidence_ids. The runtime rejects malformed outputs and unknown or duplicate evidence references. It stops on provider errors and returns partial results. A completed run means the sequence completed, not that any claim is true. All proposals remain PROPOSED. Evidence ID membership does not verify evidence content, authenticity or support.

## Maturity and limitations

- Implemented: provider interface, fixed role orchestration, structured parsing, reference membership checks, partial failure reporting and JSON serialization.
- Test coverage: deterministic success, invalid responses, known references, provider failure and invalid questions.
- Not implemented: live model integration, scientific verification of generated claims, persistent memory, full TECT-X transitions, independent reproduction or external benchmarking.
- No network calls or model credentials are required for the mock provider.

Run `pytest` from the repository root. Passing tests do not establish scientific validity. Integrate the existing verification engine and add independently evaluated benchmarks before treating outputs as supported findings.
