import json
from pathlib import Path


def test_visual_resource_matrix_has_expected_research_coverage():
    path = Path("config/aasha_visual_resource_matrix.json")
    matrix = json.loads(path.read_text(encoding="utf-8"))
    assert len(matrix["resource_matrix"]) == 30
    assert len(matrix["architecture_layers"]) == 12
    assert len(matrix["mechanic_taxonomy"]) == 24
    assert len(matrix["deep_audit_gates"]) == 15
    assert {row["decision"] for row in matrix["resource_matrix"]} <= {
        "HATCHABLE", "ADAPT", "REFERENCE", "REJECT"
    }
    assert all(row.get("repo") and row.get("resource") for row in matrix["resource_matrix"])
