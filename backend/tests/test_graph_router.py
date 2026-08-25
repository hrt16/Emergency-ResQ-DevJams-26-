"""Unit tests for Dynamic Graph Router & Dijkstra Evacuation Engine."""

import pytest
from routing.graph_router import DynamicGraphRouter, BLOCKED_PENALTY


@pytest.fixture
def router():
    r = DynamicGraphRouter()
    r.clear_all_hazards()
    return r


def test_graph_initialization(router):
    assert len(router.nodes_meta) >= 14
    assert len(router.exit_nodes) >= 4  # N-101, N-107, N-109, N-206
    assert router.graph.number_of_nodes() >= 14
    assert router.graph.number_of_edges() >= 13


def test_default_clear_evacuation_route(router):
    # From Retail Storefront (N-104), shortest exit is Main Entrance Lobby (N-101) via N-102
    route = router.find_safest_evacuation_path("N-104")
    assert route is not None
    assert route.is_safe is True
    assert route.destination_node == "N-101"
    assert route.path == ["N-104", "N-102", "N-101"]
    assert route.total_distance_m == 27.0  # 12m + 15m


def test_dynamic_fire_rerouting(router):
    # Place fire at N-102 (Corridor Alpha North)
    router.update_node_hazard("N-102", has_fire=True, confidence=0.95)

    # Route from N-104 will now be blocked to N-101 since N-102 is the only direct corridor from N-104
    route = router.find_safest_evacuation_path("N-104")
    assert route is not None
    # Because N-104 only connects to N-102, if N-102 is fire, N-104 is trapped -> should fallback to shelter directive
    assert route.is_safe is False
    assert "SHELTER" in route.navigational_steps[0] or "CRITICAL" in route.navigational_steps[0]

    # Test rerouting from Floor 2 (N-203 Engineering Office)
    # Normally N-203 -> N-202 -> N-205 -> N-206 (Fire Escape, 40m) or N-203 -> N-202 -> N-201 -> N-108 -> N-109 (Rear Exit)
    route_upper = router.find_safest_evacuation_path("N-203")
    assert route_upper is not None
    assert route_upper.is_safe is True
    assert route_upper.destination_node == "N-206"
    assert route_upper.path == ["N-203", "N-202", "N-205", "N-206"]

    # Block Fire Escape corridor N-205 with Fire
    router.update_node_hazard("N-205", has_fire=True)
    route_upper_diverted = router.find_safest_evacuation_path("N-203")
    assert route_upper_diverted is not None
    assert route_upper_diverted.is_safe is True
    # Should reroute down stairwell to Floor 1 rear exit N-109!
    assert route_upper_diverted.destination_node == "N-109"
    assert "N-205" not in route_upper_diverted.path
    assert "N-201" in route_upper_diverted.path
    assert "N-108" in route_upper_diverted.path


def test_smoke_penalty_avoidance(router):
    # From N-203, default is N-206 (dist 40m).
    # Path to N-109 is N-203 -> N-202 -> N-201 -> N-108 -> N-109 (10 + 15 + 8 + 15 = 48m).
    # If N-205 has heavy smoke, smoke penalty makes cost 10 + 15*5 + 15 = 100 > 48 -> should take N-109 stairwell!
    router.update_node_hazard("N-205", has_smoke=True)
    route = router.find_safest_evacuation_path("N-203")
    assert route is not None
    assert route.destination_node == "N-109"
    assert "N-205" not in route.path
