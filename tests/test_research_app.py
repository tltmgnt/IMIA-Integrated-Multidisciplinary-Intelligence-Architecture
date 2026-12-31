from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip(
    "streamlit.testing.v1", reason="Streamlit is optional; app workflow installs it"
)
AppTest = streamlit_testing.AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
PAGES = [
    "Command Center",
    "Topology & Gap Analysis",
    "Open Research Frontier",
    "Autonomous Laboratory",
    "Research Workbench",
    "Millennium Workspaces",
    "Evidence & Assurance",
]


def test_every_research_application_page_renders_without_uncaught_errors():
    for page in PAGES:
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()
        assert not app.exception, f"{page}: initial render failed: {app.exception}"
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f"{page}: page render failed: {app.exception}"
