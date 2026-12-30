"""Streamlit interface for the IMIA Ω research platform.

Run with: streamlit run app.py
The UI is a thin presentation layer over the existing IMIA package. It does not
promote scientific claims or authorize physical laboratory execution.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import streamlit as st

from imia.alr import SimulatedLabAdapter, build_experiment_spec, execute_experiment
from imia.bura import BURAPlan, BoundedFoundation, ResearchFrontierItem, assess_frontier
from imia.contracts import ScientificSystem
from imia.engine import run_analysis
from imia.examples import biology_pair
from imia.millennium import list_problems
from imia.research_workspace import add_question, init_workspace, load_workspace

st.set_page_config(page_title="IMIA Ω ResearchOS", page_icon="🧬", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.7rem; max-width: 1500px;}
      [data-testid="stMetric"] {background:rgba(120,140,160,.08); padding:14px; border-radius:12px;}
      .muted {color: #8b96a5; font-size:.9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("IMIA Ω")
st.caption("Integrated Multidisciplinary Intelligence Architecture · ResearchOS interface")
st.warning(
    "Evidence-aware research software. Generated hypotheses are proposals; "
    "simulation outputs are synthetic; software checks do not establish scientific truth."
)

pages = [
    "Command Center",
    "Topology & Gap Analysis",
    "Open Research Frontier",
    "Autonomous Laboratory",
    "Research Workbench",
    "Millennium Workspaces",
    "Evidence & Assurance",
]
page = st.sidebar.radio("Workspace", pages)
st.sidebar.divider()
st.sidebar.caption("IMIA Ω · repository-backed interface")
st.sidebar.markdown("[Source repository](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture)")
st.sidebar.caption("v0.1 application foundation · no physical instrument control")

def json_panel(value: Any, label: str = "Machine-readable result") -> None:
    st.subheader(label)
    st.code(json.dumps(value, indent=2, sort_keys=True, default=str), language="json")

def parse_system(raw: str) -> ScientificSystem:
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("A scientific-system JSON object is required.")
    return ScientificSystem.from_dict(value)

if page == "Command Center":
    st.header("Research command center")
    st.write("A unified entry point into the implemented IMIA research and assurance foundations.")
    observed, target = biology_pair()
    result = run_analysis(observed, target)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Domains represented", "5+", help="Repository domain adapters and metadata foundations.")
    c2.metric("Pipeline stages", "7", help="Observe → Represent → Validate → Analyze → Hypothesize → Verify → Preserve.")
    c3.metric("Demo graph nodes", len(observed.nodes) + len(target.nodes))
    c4.metric("Generated hypotheses", len(result.get("hypotheses", [])))
    st.subheader("Research lifecycle")
    st.progress(1.0, text="Demonstration analysis executed from the repository's synthetic biology fixture")
    st.code("Observe → Represent → Validate → Analyze → Generate hypotheses → Verify → Preserve")
    st.info("The overview runs the existing synthetic biology example. It is a software demonstration, not empirical evidence.")
    with st.expander("View demonstration analysis"):
        json_panel(result)

elif page == "Topology & Gap Analysis":
    st.header("TGA-Ω · Topology & gap analysis")
    st.write("Compare an observed scientific system with an explicitly declared target. Both inputs are validated by IMIA contracts.")
    observed, target = biology_pair()
    left, right = st.columns(2)
    with left:
        observed_raw = st.text_area("Observed system JSON", json.dumps(observed.to_dict(), indent=2), height=360)
    with right:
        target_raw = st.text_area("Target system JSON", json.dumps(target.to_dict(), indent=2), height=360)
    if st.button("Run gap analysis", type="primary"):
        try:
            observed_system = parse_system(observed_raw)
            target_system = parse_system(target_raw)
            result = run_analysis(observed_system, target_system)
            st.success("Analysis completed for the supplied structures.")
            a, b = st.columns(2)
            a.metric("Observed nodes", len(observed_system.nodes))
            b.metric("Target nodes", len(target_system.nodes))
            json_panel(result)
            st.download_button("Download analysis JSON", json.dumps(result, indent=2, default=str), "imia-analysis.json", "application/json")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            st.error(f"Input or analysis error: {exc}")

elif page == "Open Research Frontier":
    st.header("BURA-Ω · Open research frontier")
    st.write("Expand beyond a validated seed question while keeping each execution cycle finite and budgeted.")
    with st.form("bura_form"):
        foundation_id = st.text_input("Foundation ID", "seed-001")
        domain = st.selectbox("Domain", ["mathematics", "physics", "chemistry", "biology", "engineering", "interdisciplinary"])
        seed = st.text_input("Seed problem", "Characterize a declared scientific system")
        scope = st.text_area("Bounded foundation scope", "Explicit finite seed scope and assumptions")
        validation = st.selectbox("Foundation state", ["DECLARED", "BOUNDED_VALIDATED", "INDEPENDENTLY_REPRODUCED"])
        question = st.text_area("Frontier research question", "Does the observed structure extend to a broader class?")
        frontier_scope = st.text_input("Expansion scope", "Broader mathematical or scientific class")
        relation = st.selectbox("Relation to seed", ["EXTENDS_SEED", "CHALLENGES_SEED", "RELATED", "OUT_OF_SCOPE"])
        rationale = st.text_area("Rationale", "Candidate follow-up requiring independent evaluation")
        cost = st.number_input("Estimated cycle cost", min_value=0.0, value=3.0, step=1.0)
        budget = st.number_input("Cycle budget", min_value=0.0, value=10.0, step=1.0)
        limit = st.number_input("Maximum items per cycle", min_value=1, max_value=100, value=5)
        submitted = st.form_submit_button("Assess frontier", type="primary")
    if submitted:
        try:
            foundation = BoundedFoundation(foundation_id, domain, seed, scope, validation_state=validation)
            item = ResearchFrontierItem("frontier-001", question, frontier_scope, relation, rationale, cost)
            plan = BURAPlan(foundation=foundation, frontier=(item,), cycle_budget=budget, cycle_limit=int(limit))
            json_panel(assess_frontier(plan))
            st.caption("Assessment creates a finite plan only. It does not execute research or promote claims.")
        except (ValueError, TypeError) as exc:
            st.error(str(exc))

elif page == "Autonomous Laboratory":
    st.header("IMIA-ALR Ω · Autonomous laboratory research")
    st.write("Create a validated experiment specification and run the deterministic simulator. No physical instrument adapter is included.")
    with st.form("alr_form"):
        experiment_id = st.text_input("Experiment ID", "pilot-001")
        title = st.text_input("Experiment title", "Response comparison")
        objective = st.text_area("Objective", "Compare candidate response models.")
        sample_ids = st.text_input("Sample IDs (comma separated)", "sample-001")
        instrument = st.text_input("Instrument identifiers (comma separated)", "simulated-spectrometer")
        action = st.text_input("Protocol action", "equilibrate")
        measurement = st.text_input("Measurement name", "response")
        unit = st.text_input("Measurement unit", "arbitrary_unit")
        risk = st.selectbox("Declared risk level", ["low", "moderate", "high", "prohibited"])
        submitted = st.form_submit_button("Validate & simulate", type="primary")
    if submitted:
        try:
            spec = build_experiment_spec(
                experiment_id=experiment_id, title=title, objective=objective,
                sample_ids=[x.strip() for x in sample_ids.split(",") if x.strip()],
                instruments=[x.strip() for x in instrument.split(",") if x.strip()],
                protocol=[{"step": 1, "action": action}],
                measurements=[{"name": measurement, "unit": unit}],
                risk_level=risk, human_supervision_required=True,
            )
            record = execute_experiment(spec, SimulatedLabAdapter())
            st.success("Specification validated; deterministic simulation completed.")
            st.info("Synthetic simulation only. No physical measurement was taken.")
            json_panel(record, "Simulation execution record")
            st.download_button("Download execution record", json.dumps(record, indent=2), "imia-alr-simulation.json", "application/json")
        except (ValueError, TypeError, PermissionError) as exc:
            st.error(str(exc))

elif page == "Research Workbench":
    st.header("IMIA Ω · Research Workbench")
    st.write("Capture a research question in the repository's versioned, local workspace. Question intake is not a proof attempt or a solution claim.")
    workspace_path = Path(os.environ.get("IMIA_WORKSPACE_PATH", ".imia/research-workspace.json")).expanduser()
    st.caption(f"Local workspace file: {workspace_path}")
    if workspace_path.exists():
        try:
            saved_workspace = load_workspace(workspace_path)
            st.metric("Saved research questions", len(saved_workspace["questions"]))
            if saved_workspace["questions"]:
                with st.expander("Previously saved questions", expanded=True):
                    for item in reversed(saved_workspace["questions"]):
                        st.markdown(f"**{item['title']}** · {item['domain']} · {item['status']}")
                        st.write(item["question"])
                        st.caption(f"Scope: {item['scope']} · Desired output: {item['desired_output']}")
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            st.error(f"Could not read the local workspace: {exc}")
    with st.form("research_intake_form"):
        research_title = st.text_input("Research title", "P versus NP investigation")
        research_question = st.text_area("Research question", "N vs NP solution", height=110)
        research_domain = st.selectbox(
            "Domain",
            ["mathematics", "physics", "chemistry", "biology", "engineering", "AI research", "interdisciplinary"],
        )
        research_scope = st.text_area(
            "Scope and model assumptions",
            "Standard deterministic polynomial-time complexity classes and polynomial-time reductions.",
        )
        desired_output = st.text_input(
            "Desired output",
            "A proof or counterexample with explicit definitions, dependencies, formal checks, and independent review.",
        )
        assumptions_raw = st.text_area("Assumptions (one per line)", "Standard Turing-machine model")
        save_question = st.form_submit_button("Save research question", type="primary")
    if save_question:
        try:
            if not workspace_path.exists():
                init_workspace(workspace_path)
            record = add_question(
                workspace_path,
                title=research_title,
                question=research_question,
                domain=research_domain,
                scope=research_scope,
                desired_output=desired_output,
                assumptions=[line.strip() for line in assumptions_raw.splitlines() if line.strip()],
            )
            st.success(f"Saved question {record['id']} to the local IMIA workspace.")
            st.info("Saved means recorded, not validated, solved, independently reproduced, or accepted.")
            st.json(record)
        except (OSError, ValueError, KeyError) as exc:
            st.error(f"Research intake error: {exc}")
    st.caption("Persistence is local to the app host unless IMIA_WORKSPACE_PATH is configured to a durable mounted volume. Do not deploy this unauthenticated local workspace with sensitive data.")

elif page == "Millennium Workspaces":
    st.header("Millennium research registry")
    st.write("Structured research workspaces organize obligations and computational support. They do not claim to solve or certify any open problem.")
    problems = list_problems()
    selected = st.selectbox("Research track", problems, format_func=lambda p: p.title)
    st.subheader(selected.title)
    st.caption(selected.field)
    st.markdown("**Registered target**")
    st.write(selected.target)
    st.markdown("**Core obligations**")
    for item in selected.core_obligations:
        st.markdown(f"- {item}")
    st.markdown("**Computational support**")
    for item in selected.computational_support:
        st.markdown(f"- {item}")
    st.markdown("**Formal-verification boundary**")
    st.write(selected.formal_verification_boundary)
    st.markdown("**Acceptance criteria**")
    for item in selected.acceptance_criteria:
        st.markdown(f"- {item}")
    st.caption("Problem status must be revalidated against the Clay Mathematics Institute before a campaign.")

elif page == "Evidence & Assurance":
    st.header("ResearchOS / TECT · Evidence & assurance")
    st.write("Read-only assurance view. Supply snapshots produced by the repository's orchestrator and registries; missing inputs remain unknown.")
    st.caption("No connected live registry is assumed. This page does not fabricate a passing status.")
    snapshot_fields = {
        "orchestrator": {"state": "UNKNOWN", "queued_questions": [], "processed_questions": [], "results": [], "events": []},
        "cycle_assurance": {"dossiers": []},
        "approvals": {"records": []},
        "independent_reviews": {"records": []},
        "scheduler": {"tasks": []},
        "research_learning": {},
    }
    supplied = {}
    with st.form("assurance_form"):
        for name, default in snapshot_fields.items():
            raw = st.text_area(f"{name.replace('_', ' ').title()} snapshot JSON", json.dumps(default, indent=2), height=120)
            supplied[name] = raw
        submitted = st.form_submit_button("Inspect assurance snapshots", type="primary")
    if submitted:
        try:
            parsed = {name: json.loads(raw) for name, raw in supplied.items()}
            from imia.research_assurance_dashboard import build_research_assurance_dashboard
            report = build_research_assurance_dashboard(
                orchestrator_snapshot=parsed["orchestrator"],
                cycle_assurance=parsed["cycle_assurance"],
                approval_registry_snapshot=parsed["approvals"],
                independent_review_snapshot=parsed["independent_reviews"],
                scheduler_snapshot=parsed["scheduler"],
                research_learning_snapshot=parsed["research_learning"],
            )
            json_panel(report, "Read-only assurance report")
            st.caption("Snapshot validation is not authentication, independent review, or acceptance of scientific claims.")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            st.error(f"Snapshot error: {exc}")

st.divider()
st.caption("IMIA Ω · Evidence before acceptance · Human authorization before consequential action")
