"""IMIA command-line interface."""
import argparse
import json
from pathlib import Path

from .contracts import ScientificSystem
from .engine import run_analysis
from .examples import biology_pair
from .workflow import run_problem, save_artifact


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
    args = parser.parse_args()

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
