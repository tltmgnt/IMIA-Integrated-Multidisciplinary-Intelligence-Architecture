# IMIA Ω Research Application

A Streamlit interface over the repository's existing Python capabilities.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[app]"
streamlit run app.py
```

The app provides:
- **Command Center:** runs the repository's synthetic biology demonstration.
- **Topology & Gap Analysis:** validates caller-supplied scientific-system JSON and runs the existing analysis engine.
- **Open Research Frontier:** creates and assesses a finite BURA-Ω research cycle.
- **Autonomous Laboratory:** validates an ALR experiment specification and runs only the deterministic simulated adapter.
- **Millennium Workspaces:** browses the six registered research tracks and their obligations.
- **Evidence & Assurance:** validates caller-supplied snapshots with the existing read-only ResearchOS assurance dashboard.

## Safety and evidence boundaries

The application does not bundle a physical instrument adapter, connect to live laboratory hardware, or bypass authorization. Simulation measurements are synthetic. Research plans do not execute research. The assurance page is snapshot-driven and does not assume live registry connectivity. A successful software operation does not establish scientific truth, theorem validity, source authenticity, or independent reproduction.

## Current implementation scope

This is the first application foundation, not a complete production deployment. Authentication, multi-user tenancy, persistent server-side project storage, live connector integrations, deployment configuration, and institution-specific authorization remain future work. Do not expose the app publicly with sensitive research data until authentication, authorization, secrets management, and deployment security are implemented and reviewed.
