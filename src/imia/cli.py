"""IMIA command-line interface."""
import argparse
import json
from pathlib import Path
from .contracts import ScientificSystem
from .engine import run_analysis
from .examples import biology_pair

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
    args = parser.parse_args()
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
        Path(args.out).write_text(report + "\n", encoding="utf-8")
        print(f"Report written to {args.out}")
    else:
        print(report)

if __name__ == "__main__":
    main()
