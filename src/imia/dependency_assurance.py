"""Dependency closure checks for the bounded formal obligation registry."""
from imia.automatic_invalidation import _deps
from imia.transactional_discharge import _schema


def dependency_report(db, child):
    """Inspect all ancestors in the caller's transaction; fail closed on cycles."""
    _schema(db)
    _deps(db)
    visiting, visited, blockers = set(), set(), set()

    def visit(node):
        if node in visiting:
            raise ValueError("dependency cycle")
        if node in visited:
            return
        visiting.add(node)
        for (parent,) in db.execute(
            "SELECT parent FROM formal_dependencies WHERE child=? ORDER BY parent", (node,)
        ).fetchall():
            row = db.execute("SELECT state FROM formal_obligations WHERE id=?", (parent,)).fetchone()
            if row is None or row[0] != "DISCHARGED":
                blockers.add(parent)
            visit(parent)
        visiting.remove(node)
        visited.add(node)

    visit(child)
    return {"schema": "imia.dependency-assurance.v1", "obligation": child,
            "ancestors": sorted(visited - {child}), "blockers": sorted(blockers),
            "eligible": not blockers, "scope": "coefficient_list_equality",
            "millennium_solution": False}
