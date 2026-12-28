import dataclasses

from src.core.strategic import CognitionProfile


def test_capacity_service_signature_unchanged_by_role_model_fork():
    field_names = {f.name for f in dataclasses.fields(CognitionProfile)}
    assert field_names == {
        "max_active_projects",
        "max_leads",
        "max_concerns",
        "max_candidate_zones",
        "max_hypotheses",
        "max_turning_points",
        "interruption_resistance",
        "resistance_multiplier",
        "detour_breadth",
        "reserved_detour_depth",
        "max_committed_intentions",
    }
