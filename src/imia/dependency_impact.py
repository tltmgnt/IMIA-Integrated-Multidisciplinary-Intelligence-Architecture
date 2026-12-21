"""Explicit dependency impact analysis; no automatic scientific verdicts."""
from collections import deque


class DependencyGraph:
    """Edges run from prerequisite to dependent; node IDs are opaque strings."""
    def __init__(self, nodes, edges):
        nodes = list(nodes)
        if any(not isinstance(n, str) or not n.strip() for n in nodes):
            raise ValueError("nonempty node IDs required")
        if len(set(nodes)) != len(nodes):
            raise ValueError("duplicate node")
        self._children = {n: set() for n in nodes}
        self._parents = {n: set() for n in nodes}
        for source, target in edges:
            if source not in self._children or target not in self._children:
                raise ValueError("unknown edge endpoint")
            self._children[source].add(target)
            self._parents[target].add(source)

    def affected(self, changed):
        """Return sorted transitive dependents, excluding changed nodes.

        Cycles are permitted; visited tracking guarantees termination. A changed
        node is reported separately even when reachable from another changed node.
        """
        changed = set(changed)
        if not changed <= self._children.keys():
            raise ValueError("unknown changed node")
        seen = set(changed)
        queue = deque(sorted(changed))
        while queue:
            for child in sorted(self._children[queue.popleft()]):
                if child not in seen:
                    seen.add(child)
                    queue.append(child)
        return sorted(seen - changed)

    def prerequisites(self, node):
        """Return direct prerequisites in deterministic order."""
        if node not in self._parents:
            raise ValueError("unknown node")
        return sorted(self._parents[node])

    def impact(self, changed):
        changed = set(changed)
        return {"changed": sorted(changed), "affected": self.affected(changed)}


def reopen_dependents(graph, changed, controller, claim_ids, actor):
    """Reopen supported/reproduced dependent claims in a supplied controller.

    claim_ids maps graph nodes to controller claim IDs. Changed nodes themselves
    are not reopened here. Validate references before making transitions.
    """
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("actor required")
    report = graph.impact(changed)
    if len(set(claim_ids.values())) != len(claim_ids):
        raise ValueError("duplicate claim mapping")
    if not set(claim_ids) <= graph._children.keys():
        raise ValueError("unknown mapped node")
    statuses = {node: controller.claim(cid)["status"] for node, cid in claim_ids.items()}
    reopened = []
    for node in report["affected"]:
        if node in claim_ids and statuses[node] in {"supported", "reproduced"}:
            controller.transition(claim_ids[node], "under_review", actor,
                                  "Upstream dependency changed; renewed review required")
            reopened.append(claim_ids[node])
    return {**report, "reopened_claims": reopened}
