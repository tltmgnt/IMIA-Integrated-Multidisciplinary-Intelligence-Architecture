# TECT-X controller and scientific memory

The controller records explicit claim lifecycle decisions and replays them from a JSON event history. It is a separate prototype; it is not yet wired into the agent runtime or review gate.

## Lifecycle

- proposed → under_review
- under_review → supported, rejected, or inconclusive
- inconclusive, rejected, supported, reproduced → under_review
- supported → reproduced

Support requires evidence references; reproduction additionally requires a reproduction record identifier. Actors and rationales are required. These are bookkeeping gates, not proof that evidence is valid or that reproduction occurred.

## Example

```python
from imia.tect_controller import Controller

c = Controller()
c.propose("claim-1", "A testable statement", "research-agent")
c.transition("claim-1", "under_review", "reviewer", "Inspect sources")
c.transition("claim-1", "supported", "reviewer", "Assessment recorded", ["evidence-1"])
c.save("memory.json")
restored = Controller.load("memory.json")
assert restored.claim("claim-1")["status"] == "supported"
```

## Limitations

This is local, explicit, single-writer JSON persistence. It is not a database, does not provide concurrent writes or crash-safe transactions, and is not tamper-evident. Evidence references and reproduction identifiers are caller-supplied strings; the controller does not validate their existence, quality, independence or authenticity. Loading replays and validates lifecycle transitions, not scientific truth. No automatic promotion or external experiment execution occurs.

## Next integration

Connect the review gate to the controller, resolve evidence against the evidence registry, require structured reproduction records, and add end-to-end tests and a benchmark before claiming integrated assurance.
