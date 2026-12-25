"""IMIA command-line interface."""
import argparse
import json
from pathlib import Path

from .contracts import ScientificSystem
from .engine import run_analysis
from .examples import biology_pair
from .research_workspace import (\n    add_evidence, add_project, add_question, init_workspace, load_workspace, set_progress,\n)\nfrom .research_navigator import (
    get_pathway,
    learning_plan,
    load_catalog,
    recommend_methods,
    resolve_resources,
    search_topics,
)
from .tga_omega import GapDefinition, TopologyState, analyze_recursive_gap
from .workflow import run_problem, save_artifact


def load_gap_definition(data):
    """Load an explicitly declared recursive TGA gap from JSON data."""
    if not isinstance(data, dict):
        raise TypeError("gap definition must be a JSON object")

    def load_state(value):
        if not isinstance(value, dict):
            raise TypeError("current and target states must be JSON objects")
        return TopologyState(
            nodes=tuple(value.get("nodes", ())),
            edges=tuple(tuple(edge) for edge in value.get("edges", ())),
            constraints=value.get("constraints", {}),
            evidence=value.get("evidence", {}),
        )

    return GapDefinition(
        gap_id=data["gap_id"],
        label=data["label"],
        current=load_state(data["current"]),
        target=load_state(data["target"]),
        children=tuple(load_gap_definition(child) for child in data.get("children", ())),
    )


def load_system(path):
    return ScientificSystem.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    parser = argparse.ArgumentParser(prog="imia")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    validate = sub.add_parser("validate")
    validate.add_argument("file")
    analyze = sub.add_parser("analyze")
    analyze.add_argument("observed")
    analyze.add_argument("target")
    analyze.add_argument("--out", default="-")
    solve = sub.add_parser("solve", help="run bounded integer optimization workflow")
    solve.add_argument("problem")
    solve.add_argument("--out", default="run-artifact.json")
    solve.add_argument("--max-states", type=int, default=100000)
    tga = sub.add_parser("tga", help="compare and recursively analyze declared topology gaps")
    tga.add_argument("gap", help="JSON file containing a recursive TGA gap definition")
    tga.add_argument("--out", default="-")
    tga.add_argument("--max-depth", type=int, default=8)
    tga.add_argument("--max-nodes", type=int, default=256)
    research = sub.add_parser("research", help="navigate the curated researcher knowledge catalog")
    research_sub = research.add_subparsers(dest="research_command", required=True)
    topics = research_sub.add_parser("topics", help="search research competencies")
    topics.add_argument("query", nargs="?", default="")
    topics.add_argument("--domain")
    research_sub.add_parser("pathways", help="list available learning pathways")
    pathway = research_sub.add_parser("pathway", help="show one learning pathway")
    pathway.add_argument("pathway_id")
    plan = research_sub.add_parser("plan", help="build a prerequisite-aware learning plan")
    plan.add_argument("concept_id")
    methods = research_sub.add_parser("methods", help="rank method routes by keyword overlap")
    methods.add_argument("query")
    methods.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    if args.command == "research":
        catalog = load_catalog()
        if args.research_command == "topics":
            result = search_topics(args.query, domain=args.domain, catalog=catalog)
        elif args.research_command == "pathways":
            result = catalog["pathways"]
        elif args.research_command == "pathway":
            result = get_pathway(args.pathway_id, catalog=catalog)
            result = {**result, "resolved_resources": resolve_resources(result["resources"], catalog=catalog)}
        elif args.research_command == "plan":
            result = {
                "target": args.concept_id,
                "learning_order": learning_plan(args.concept_id, catalog=catalog),
                "note": "Curated prerequisites are advisory; completing this plan does not certify competence or validate claims.",
            }
        else:
            result = {
                "ranking_basis": "transparent lexical overlap with curated method descriptions; review assumptions and limits before selection",
                "methods": recommend_methods(args.query, catalog=catalog, limit=args.limit),
            }
        print(json.dumps(result, indent=2, sort_keys=True))
        return

    if args.command == "tga":
        gap = load_gap_definition(json.loads(Path(args.gap).read_text(encoding="utf-8")))
        result = analyze_recursive_gap(gap, max_depth=args.max_depth, max_nodes=args.max_nodes)
        report = json.dumps(result, indent=2, sort_keys=True)
        if args.out == "-":
            print(report)
        else:
            Path(args.out).write_text(report + "\n", encoding="utf-8")
            print(f"TGA report written to {args.out}")
        if result["analysis_status"] != "ANALYZED":
            raise SystemExit(2)
        return

    if args.command == "solve":
        problem = json.loads(Path(args.problem).read_text(encoding="utf-8"))
        result = run_problem(problem, max_states=args.max_states)
        save_artifact(result, args.out)
        print(json.dumps({
            "run_id": result["run_id"],
            "candidate": result["candidate"],
            "verification": result["verification"],
            "disposition": result["disposition"],
            "artifact": args.out,
            "artifact_digest": result["artifact_digest"],
        }, indent=2, sort_keys=True))
        return

    if args.command == "validate":
        errors = load_system(args.file).validate()
        print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
        raise SystemExit(1 if errors else 0)
    if args.command == "demo":
        observed, target = biology_pair()
    else:
        observed, target = load_system(args.observed), load_system(args.target)
    report = json.dumps(run_analysis(observed, target), indent=2, sort_keys=True)
    if args.command == "analyze" and args.out != "-":
        Path(args.out).write_text(report + "\\n", encoding="utf-8")
        print(f"Report written to {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
