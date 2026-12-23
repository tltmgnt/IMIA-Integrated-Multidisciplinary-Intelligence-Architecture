"""Evaluate cross-track evidence envelope integrity and render a cycle report."""
import hashlib
import json
import sys
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

root = Path(sys.argv[1])
report = json.loads((root / "results.json").read_text())
def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

checks = []
for c in report["campaigns"]:
    envelope = {"problem_id": c["problem_id"], "probe": c["probe"],
                "probe_digest": c["probe_digest"]}
    encoded = json.dumps(envelope, sort_keys=True)
    restored = json.loads(encoded)
    valid = digest(restored["probe"]) == restored["probe_digest"]
    altered = json.loads(encoded)
    altered["probe"]["scope"] += " [altered]"
    rejected = digest(altered["probe"]) != altered["probe_digest"]
    checks.append({"problem_id": c["problem_id"], "round_trip": valid,
                   "alteration_detected": rejected})
cross = {"hypothesis": "A common evidence envelope preserves integrity across all six tracks",
         "checks": checks, "status": "SUPPORTED" if len(checks) == 6 and all(
             x["round_trip"] and x["alteration_detected"] for x in checks) else "FAILED",
         "limitation": "Engineering integrity test only; hashes do not establish truth or independent provenance."}
(root / "cross-problem-evaluated.json").write_text(json.dumps(cross, indent=2) + "\n")
styles = getSampleStyleSheet()
story = []
def para(s, style="BodyText"):
    story.append(Paragraph(escape(str(s)), styles[style]))
    story.append(Spacer(1, 8))
para("IMIA M50 native research cycle", "Title")
para("Run: " + report["run_id"])
para("Assurance: " + report["assurance"] + ". No mathematical solution claimed.")
for c in report["campaigns"]:
    para(c["title"], "Heading2")
    para("Scope: " + c["probe"]["scope"])
    para("Output: " + json.dumps(c["probe"]["output"]))
    para("Local check: " + str(c["probe"]["check"]) + "; independent reproduction: " + c["independent_reproduction"])
    para("Probe digest: " + c["probe_digest"])
para("Cross-problem discovery", "Heading2")
para(cross["hypothesis"] + ": " + cross["status"])
para(cross["limitation"])
para("ResearchOS assessments: " + str(len(report.get("researchos_assessments", []))))
para("Formal proof and independent reproduction remain unperformed.")
SimpleDocTemplate(str(root / "cycle-report.pdf")).build(story)
if cross["status"] != "SUPPORTED":
    raise SystemExit("cross-track integrity check failed")
