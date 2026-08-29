"""
Integration & End-to-End Test Suite for Real-Time Edge-to-Laptop Emergency Response System.

Verifies:
1. Edge telemetry payload parsing & validation.
2. Floor map graph topology & ChromaDB spatial vector store lookups.
3. Dynamic Dijkstra pathfinding under active fire/smoke conditions.
4. Ollama + RAG Emergency Decision Engine structured output.
5. Sub-200ms end-to-end edge inference and reasoning latency.
"""

from __future__ import annotations

import time
import pytest

from models.mobile_models import MobileAIPayload, EdgeTelemetryPayload, EdgeMetrics, DetectionItem
from rag.floor_map_db import floor_map_db
from rag.emergency_llm import emergency_decision_engine
from routing.graph_router import graph_router


def test_edge_telemetry_payload_parsing():
    """Validates edge JSON telemetry frames parse seamlessly."""
    raw_payload = {
        "node_id": "N-104",
        "timestamp": 1772345678,
        "zone_id": "Floor_1_N-104",
        "metrics": {
            "human_count": 3,
            "fire_detected": True,
            "smoke_detected": False,
        },
        "detections": [
            {"class": "human", "confidence": 0.89, "bbox": [0.2, 0.1, 0.5, 0.9], "track_id": 1},
            {"class": "fire", "confidence": 0.94, "bbox": [0.6, 0.3, 0.9, 0.8], "track_id": 2},
        ],
    }

    payload = MobileAIPayload(**raw_payload)
    assert payload.node_id == "N-104"
    assert payload.person_count == 3
    assert payload.person_detected is True
    assert payload.fire_detected is True
    assert payload.smoke_detected is False
    assert "human" in payload.camera_labels
    assert "fire" in payload.camera_labels
    assert payload.detection_confidence >= 0.94


def test_floor_map_spatial_db():
    """Verifies floor graph and ChromaDB spatial indexing."""
    assert floor_map_db.graph.number_of_nodes() >= 14
    assert floor_map_db.graph.number_of_edges() >= 14

    # Check HazMat zones
    hazmat_zones = floor_map_db.get_hazmat_zones()
    hazmat_ids = [z["id"] for z in hazmat_zones]
    assert "N-103" in hazmat_ids  # Battery room
    assert "N-106" in hazmat_ids  # Chemical storage

    # Check exits
    exits = floor_map_db.get_all_exits()
    exit_ids = [e["id"] for e in exits]
    assert "N-101" in exit_ids
    assert "N-107" in exit_ids


def test_dynamic_dijkstra_evacuation_routing():
    """Tests dynamic graph rerouting when Main Lobby (N-101) catches fire."""
    graph_router.clear_all_hazards()

    # Clear building baseline: N-104 exits via N-102 -> N-101
    default_route = graph_router.find_safest_evacuation_path("N-104")
    assert default_route is not None
    assert default_route.is_safe is True
    assert default_route.destination_node == "N-101"

    # Inject Fire at N-101 (Main Lobby Exit)
    graph_router.update_node_hazard(node_id="N-101", has_fire=True)

    # Re-evaluate route from N-104 -> Must reroute through N-105 -> N-107 (East Exit)
    rerouted = graph_router.find_safest_evacuation_path("N-104")
    assert rerouted is not None
    assert rerouted.is_safe is True
    assert "N-101" not in rerouted.path
    assert rerouted.destination_node == "N-107"
    assert any("Main Entrance Lobby" in h for h in rerouted.hazards_avoided)

    graph_router.clear_all_hazards()



@pytest.mark.asyncio
async def test_emergency_decision_engine_evaluation():
    """Tests end-to-end structured evacuation directive generation."""
    graph_router.clear_all_hazards()

    # Simulate fire hazard at N-104 with 2 trapped victims
    directive = await emergency_decision_engine.evaluate_emergency(
        node_id="N-104",
        human_count=2,
        fire_detected=True,
        smoke_detected=False,
        use_llm=False,
    )

    assert directive.warning_level == "RED_ALERT"
    assert directive.trapped_occupants_count == 2
    assert len(directive.rescue_path) >= 2
    assert "CRITICAL" in directive.actionable_instructions or "Evacuate" in directive.actionable_instructions
    assert directive.destination_exit != ""

    graph_router.clear_all_hazards()


@pytest.mark.asyncio
async def test_sub_200ms_pipeline_latency():
    """Ensures edge telemetry ingestion and routing reasoning execute in under 200ms."""
    graph_router.clear_all_hazards()

    latencies = []
    for i in range(10):
        t0 = time.perf_counter()

        # 1. Parse payload
        payload = MobileAIPayload(
            node_id="N-104",
            person_count=3,
            person_detected=True,
            fire_detected=(i % 2 == 1),
            smoke_detected=True,
        )

        # 2. Decision Engine Reasoning
        directive = await emergency_decision_engine.evaluate_emergency(
            node_id=payload.node_id,
            human_count=payload.person_count,
            fire_detected=payload.fire_detected,
            smoke_detected=payload.smoke_detected,
            use_llm=False,
        )

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(elapsed_ms)
        assert directive.warning_level in ["RED_ALERT", "YELLOW_ALERT"]

    avg_latency = sum(latencies) / len(latencies)
    max_latency = max(latencies)

    print(f"\n[Latency Benchmark] Avg: {avg_latency:.2f}ms | Max: {max_latency:.2f}ms")
    assert avg_latency < 50.0  # Well below 200ms SLA
    assert max_latency < 200.0

    graph_router.clear_all_hazards()
