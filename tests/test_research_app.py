import pytest

pytest.importorskip(
    "streamlit", reason="Streamlit is an optional app extra; the app workflow installs it"
)

from streamlit.testing.v1 import AppTest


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
        app = AppTest.from_file("app.py", default_timeout=30).run()
        assert not app.exception, f"{page}: initial render failed: {app.exception}"
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f"{page}: page render failed: {app.exception}"
