import pytest
from imia.lean_proof_graph import parse_graph


def test_selected_edges():
    out = "IMIA48|NODE|A\nIMIA48|NODE|B\nIMIA48|EDGE|A|B\nIMIA48|END\n"
    assert parse_graph(out, ["A", "B"]) == {"A": ["B"], "B": []}


@pytest.mark.parametrize("out", [
    "IMIA48|NODE|A\n",
    "IMIA48|NODE|A\nIMIA48|NODE|A\nIMIA48|END",
    "IMIA48|NODE|A\nIMIA48|EDGE|A|B\nIMIA48|END",
    "IMIA48|NODE|A\nIMIA48|END\nIMIA48|END",
    "IMIA48|NODE|A\nIMIA48|EDGE|A|A\nIMIA48|EDGE|A|A\nIMIA48|END",
])
def test_invalid_protocol(out):
    with pytest.raises(ValueError):
        parse_graph(out, ["A"])
