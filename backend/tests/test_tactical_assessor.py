"""Unit tests for Tactical Risk Assessor and Rescue Brief generation."""

import pytest
from rag.tactical_assessor import TacticalRiskAssessor
from routing.graph_router import DynamicGraphRouter


@pytest.mark.asyncio
async def test_tactical_brief_clear_building():
    assessor = TacticalRiskAssessor()
    assessor.router.clear_all_hazards()

    brief = await assessor.generate_tactical_brief(
        origin_node_id="N-101",
        detected_victims_count=0,
        fire_detected=False,
        smoke_detected=False,
    )

    assert brief is not None
    assert brief.severity_level == "SAFE"
    assert brief.shelter_in_place_required is False
    assert len(brief.first_responder_directives) > 0


@pytest.mark.asyncio
async def test_tactical_brief_fire_outbreak():
    assessor = TacticalRiskAssessor()
    assessor.router.clear_all_hazards()

    brief = await assessor.generate_tactical_brief(
        origin_node_id="N-104",
        detected_victims_count=2,
        fire_detected=True,
        smoke_detected=True,
    )

    assert brief is not None
    assert brief.severity_level == "EVACUATE_IMMEDIATE"
    assert len(brief.trapped_victims_summary) == 1
    assert brief.trapped_victims_summary[0].count == 2
    assert brief.trapped_victims_summary[0].node_id == "N-104"
    assert len(brief.hazmat_warnings) > 0  # N-104 is adjacent to Room 103 UPS
    assert len(brief.first_responder_directives) > 0
