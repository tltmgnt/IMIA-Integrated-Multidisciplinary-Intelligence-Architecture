import json

import pytest

from imia.cli import main


def test_tga_cli_writes_recursive_report(tmp_path, monkeypatch):
    source = tmp_path / "gap.json"
    output = tmp_path / "report.json"
    source.write_text(json.dumps({
        "gap_id": "root",
        "label": "Research capability",
        "current": {"nodes": ["problem"], "edges": []},
        "target": {
            "nodes": ["problem", "review"],
            "edges": [["problem", "review"]],
            "evidence": {"independent_review": "REPRODUCED"},
        },
        "children": [{
            "gap_id": "evidence",
            "label": "Evidence",
            "current": {"nodes": ["record"], "edges": []},
            "target": {
                "nodes": ["record"],
                "edges": [],
                "evidence": {"reproduction": "REPRODUCED"},
            },
        }],
    }))
    monkeypatch.setattr(
        "sys.argv",
        ["imia", "tga", str(source), "--out", str(output), "--max-depth", "3"],
    )
    main()
    report = json.loads(output.read_text())
    assert report["analysis_status"] == "ANALYZED"
    assert report["root"]["children"][0]["gap_id"] == "evidence"
    assert report["assurance"]["claim_promotion"] == "NOT_AUTHORIZED"


def test_tga_cli_rejects_incomplete_recursive_budget(tmp_path, monkeypatch):
    source = tmp_path / "gap.json"
    source.write_text(json.dumps({
        "gap_id": "root",
        "label": "Root",
        "current": {"nodes": []},
        "target": {"nodes": []},
        "children": [{
            "gap_id": "child",
            "label": "Child",
            "current": {"nodes": []},
            "target": {"nodes": []},
        }],
    }))
    monkeypatch.setattr("sys.argv", ["imia", "tga", str(source), "--max-depth", "0"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
