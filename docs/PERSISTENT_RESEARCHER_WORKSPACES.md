# Persistent Researcher Workspaces

**Status:** local JSON workspace reference implementation.

A workspace stores structured research questions, self-reported learning progress, project-to-pathway links, and references to project evidence. It is intended as a lightweight local record, not a synchronized multi-user database.

## Quick start

```bash
imia workspace init research-workspace.json

imia workspace question add research-workspace.json \
  --title "Does the proposed model generalize?" \
  --question "Under what assumptions does the result extend to the target class?" \
  --domain mathematics \
  --scope "The explicitly defined target class" \
  --desired-output "Proof, counterexample, or calibrated inconclusive report" \
  --assumption "Definitions and domain are fixed"

imia workspace question list research-workspace.json

# Progress is deliberately marked by the researcher.
imia workspace progress set research-workspace.json question_formulation completed \
  --note "Reviewed and self-assessed"

imia workspace progress list research-workspace.json

# Connect a project to one of the curated knowledge pathways.
imia workspace project add research-workspace.json \
  --title "Generalization investigation" --pathway mathematics

# Attach a source/artifact reference to that project.
imia workspace evidence research-workspace.json PROJECT_ID \
  --label "Candidate preprint" --uri "https://example.org/preprint" --kind paper
```

The workspace file is ordinary JSON and can be backed up or reviewed with standard tools. Initialization refuses to overwrite an existing file. Mutations use a temporary file followed by an atomic replacement. The format is versioned; this initial implementation does not yet provide schema migration, concurrent-writer locking, encryption, remote synchronization, or access control. Avoid storing secrets or sensitive participant data in the workspace.

## Record semantics and assurance boundaries

- **Research question:** retains title, question, domain, scope, desired output, assumptions, creation time, and an open workflow status. The intake fields are researcher-declared, not automatically validated.
- **Learning progress:** one record per catalog concept with `not_started`, `in_progress`, `completed`, or `revisit`. Status is self-reported workflow progress, not a competence assessment or certification.
- **Project pathway:** associates a project with a curated pathway and optionally an intake question. The pathway is navigational metadata, not a scientific protocol.
- **Evidence reference:** stores a label, URI, kind, and note. New references begin as `unassessed`; adding a link does not authenticate, inspect, reproduce, or validate the referenced material.

The workspace does not promote scientific claims. A paper link, dataset URI, code repository, experiment record, or formal-check reference is not itself evidence of correctness. Claim acceptance remains governed by the separate verification and review workflows.

## Python API

```python
from imia.research_workspace import (
    init_workspace, add_question, set_progress, add_project, add_evidence,
    load_workspace,
)

path = "research-workspace.json"
init_workspace(path)
question = add_question(
    path,
    title="A scoped research question",
    question="What proposition is being investigated?",
    domain="mathematics",
    scope="Explicit domain and boundary conditions",
    desired_output="Proof or counterexample",
    assumptions=["Declared definitions"],
)
project = add_project(
    path, title="Investigation", pathway_id="mathematics",
    question_id=question["id"],
)
add_evidence(
    path, project["id"], label="Candidate source",
    uri="https://example.org/source", kind="paper",
)
set_progress(path, "question_formulation", "completed", "Self-assessed")
workspace = load_workspace(path)
```

## Validation

Run:

```bash
pytest tests/test_research_workspace.py tests/test_research_navigator.py
```

The tests cover workspace initialization and no-overwrite behavior, structured intake, progress updates and invalid states, pathway/question referential integrity, evidence references and their initial unassessed status, and CLI behavior. Test inclusion is not a claim that a CI run passed; inspect the exact commit's workflow results before treating the change as validated.
