# Coordinated scientific revalidation (IMIA 2.4)

The revalidation queue coordinates downstream claim reviews after an upstream
evidence change. It uses the explicit dependency graph and TECT-X controller;
it does not infer scientific relationships.

```python
from imia.revalidation import RevalidationQueue

queue = RevalidationQueue(graph, ["changed-source"], controller,
                          {"claim-node-a": "claim-a",
                           "claim-node-b": "claim-b"}, "integrity-monitor")
print(queue.ready())  # tasks whose affected prerequisites are resolved
```

Complete a ready task with its author, current evidence records, independent
assessments, explicit decision, reviewer and rationale:

```python
queue.complete("claim-node-a", author, records, assessments,
               "supported", reviewer, "New evidence reviewed")
```

The existing governed evidence bridge recomputes the assessment and enforces
independent reviewer input. A downstream task becomes ready only after every
affected prerequisite task has completed with a supported decision. An
inconclusive or rejected prerequisite therefore blocks downstream promotion.
Tasks are deterministic and can be serialized with `queue.save(path)`;
the TECT-X controller history must be persisted separately.

## Boundaries

This queue is an in-memory coordinator, not a distributed scheduler. The
caller supplies the graph, changed nodes, claim mapping, records and reviewer
identities. It does not authenticate identities, fetch evidence, infer missing
edges, or establish truth. Claims that were not in under_review state when
scheduled are marked blocked and require an explicit lifecycle decision before
they can be reviewed. Cyclic dependencies can result in no ready task; resolve
the cycle or use a separately governed review policy. A queue snapshot alone
does not include or replace the controller's audit history.

Run `pytest` in the project environment.
