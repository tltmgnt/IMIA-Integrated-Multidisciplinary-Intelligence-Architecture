"""Explicit dependency impact analysis; no automatic scientific verdicts."""
from collections import deque
from dataclasses import dataclass
import heapq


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


    def topological_order(self):
        """Return a deterministic prerequisite-first order; reject cyclic graphs."""
        indegree = {node: len(parents) for node, parents in self._parents.items()}
        ready = [node for node, degree in indegree.items() if degree == 0]
        heapq.heapify(ready)
        ordered = []
        while ready:
            node = heapq.heappop(ready)
            ordered.append(node)
            for child in sorted(self._children[node]):
                indegree[child] -= 1
                if indegree[child] == 0:
                    heapq.heappush(ready, child)
        if len(ordered) != len(indegree):
            blocked = sorted(node for node, degree in indegree.items() if degree > 0)
            raise ValueError("dependency cycle blocks topological ordering: " + ", ".join(blocked))
        return ordered


@dataclass(frozen=True, order=True)
class InterfaceContract:
    """A named interface at an exact, caller-declared version."""
    interface_id: str
    version: str


@dataclass(frozen=True)
class ComponentContract:
    """Interfaces provided and required by one component."""
    component_id: str
    provides: tuple[InterfaceContract, ...] = ()
    requires: tuple[InterfaceContract, ...] = ()


@dataclass(frozen=True)
class InterfaceBinding:
    """Bind one consumer requirement to one provider component."""
    consumer: str
    provider: str
    interface_id: str
    version: str


def analyze_interface_compatibility(components, bindings):
    """Validate declared provider/consumer contracts and dependency ordering.

    Compatibility means exact interface ID/version agreement in these declared
    records only. It does not establish semantic compatibility, implementation
    correctness, runtime availability, security, or evidence authenticity.
    """
    components = tuple(components)
    bindings = tuple(bindings)
    errors = []
    indexed = {}
    for component in components:
        if not isinstance(component, ComponentContract):
            errors.append("component entries must be ComponentContract records")
            continue
        if not isinstance(component.component_id, str) or not component.component_id.strip():
            errors.append("component_id must be nonempty")
            continue
        if component.component_id in indexed:
            errors.append("duplicate component: " + component.component_id)
            continue
        indexed[component.component_id] = component

    def contract_index(component, field):
        result = {}
        records = getattr(component, field)
        if not isinstance(records, (tuple, list)):
            errors.append(f"{component.component_id}: {field} must be a list or tuple")
            return result
        for contract in records:
            if not isinstance(contract, InterfaceContract):
                errors.append(f"{component.component_id}: {field} entries must be InterfaceContract records")
                continue
            if not isinstance(contract.interface_id, str) or not contract.interface_id.strip():
                errors.append(f"{component.component_id}: {field} interface_id must be nonempty")
                continue
            if not isinstance(contract.version, str) or not contract.version.strip():
                errors.append(f"{component.component_id}: {field} version must be nonempty")
                continue
            if contract.interface_id in result:
                errors.append(f"{component.component_id}: duplicate {field} interface {contract.interface_id}")
                continue
            result[contract.interface_id] = contract.version
        return result

    provides = {name: contract_index(component, "provides") for name, component in indexed.items()}
    requires = {name: contract_index(component, "requires") for name, component in indexed.items()}
    binding_index = {}
    edges = []
    for binding in bindings:
        if not isinstance(binding, InterfaceBinding):
            errors.append("binding entries must be InterfaceBinding records")
            continue
        if not isinstance(binding.consumer, str) or not isinstance(binding.provider, str):
            errors.append("binding consumer and provider IDs must be strings")
            continue
        if binding.consumer not in indexed or binding.provider not in indexed:
            errors.append(f"binding has unknown component: {binding.consumer} -> {binding.provider}")
            continue
        if binding.consumer == binding.provider:
            errors.append(f"self-dependency is not allowed: {binding.consumer}")
            continue
        if not all(isinstance(value, str) and value.strip() for value in
                   (binding.interface_id, binding.version)):
            errors.append("binding interface_id and version must be nonempty")
            continue
        key = (binding.consumer, binding.interface_id)
        if key in binding_index:
            errors.append(f"duplicate binding for {binding.consumer}:{binding.interface_id}")
            continue
        binding_index[key] = binding
        required_version = requires[binding.consumer].get(binding.interface_id)
        provided_version = provides[binding.provider].get(binding.interface_id)
        if required_version is None:
            errors.append(f"consumer {binding.consumer} does not require {binding.interface_id}")
        elif required_version != binding.version:
            errors.append(f"binding version mismatch for {binding.consumer}:{binding.interface_id}")
        if provided_version is None:
            errors.append(f"provider {binding.provider} does not provide {binding.interface_id}")
        elif provided_version != binding.version:
            errors.append(f"provider version mismatch for {binding.provider}:{binding.interface_id}")
        edges.append((binding.provider, binding.consumer))

    for consumer, interfaces in requires.items():
        for interface_id in interfaces:
            if (consumer, interface_id) not in binding_index:
                errors.append(f"missing provider binding for {consumer}:{interface_id}")

    dependency_order = []
    try:
        dependency_order = DependencyGraph(indexed.keys(), edges).topological_order()
    except ValueError as error:
        errors.append(str(error))

    errors = sorted(set(errors))
    return {
        "schema": "imia.component-interface-compatibility.v1",
        "status": "COMPATIBLE" if not errors else "INCOMPATIBLE",
        "component_ids": sorted(indexed),
        "dependency_order": dependency_order,
        "binding_count": len(binding_index),
        "errors": errors,
        "assurance": {
            "semantic_compatibility_established": False,
            "runtime_behavior_verified": False,
            "security_assessed": False,
            "dependency_safety_established": False,
        },
    }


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
