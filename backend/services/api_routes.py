"""
FastAPI route definitions: mobile WebSocket ingestion endpoint, plus REST
endpoints for health checks, device status, and incident history — useful
for debugging and for any future dashboard/frontend.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, WebSocket

from database.incident_repository import IncidentRepository
from memory.memory_store import memory_store
from models.incident_models import IncidentRead
from realtime.broadcaster import dashboard_broadcaster
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()
incident_repo = IncidentRepository()


@router.get("/health", tags=["system"])
async def health_check(request: Request):
    app_state = request.app.state
    serial_manager = getattr(app_state, "serial_manager", None)
    return {
        "status": "ok",
        "arduino_connected": serial_manager.health.connected if serial_manager else False,
        "arduino_port": serial_manager.health.port if serial_manager else None,
    }


@router.get("/status/memory", tags=["system"])
async def memory_snapshot():
    """Expose current rolling memory state for debugging/observability."""
    return memory_store.as_prompt_dict()


@router.get("/incidents", response_model=list[IncidentRead], tags=["incidents"])
async def list_incidents(limit: int = 10):
    incidents = await incident_repo.get_recent_incidents(limit=limit)
    return incidents


@router.get("/incidents/{incident_id}", response_model=IncidentRead, tags=["incidents"])
async def get_incident(incident_id: int):
    incident = await incident_repo.get_incident(incident_id)
    if incident is None:
        return {"error": "not_found"}
    return incident


@router.post("/incidents/{incident_id}/resolve", tags=["incidents"])
async def resolve_incident(incident_id: int):
    incident = await incident_repo.update_resolution_status(incident_id, status="resolved")
    if incident is None:
        return {"error": "not_found"}
    return {"id": incident.id, "resolution_status": incident.resolution_status}


# ------------------------------------------------------------------
# Dynamic Graph Routing & Tactical Rescue Endpoints
# ------------------------------------------------------------------

@router.get("/routing/graph", tags=["routing"])
async def get_building_topology():
    """Returns current floor plan nodes, edges, and active YOLO hazard states."""
    from routing.graph_router import graph_router
    return graph_router.get_topology_state()


@router.get("/routing/evacuate/{node_id}", tags=["routing"])
async def get_evacuation_route(node_id: str):
    """Calculates the dynamic shortest safest Dijkstra evacuation route from the given node."""
    from routing.graph_router import graph_router
    route = graph_router.find_safest_evacuation_path(node_id)
    if not route:
        return {"error": f"Node {node_id} not found in building graph."}
    return {
        "start_node": route.start_node,
        "start_name": route.start_name,
        "destination_node": route.destination_node,
        "destination_name": route.destination_name,
        "path": route.path,
        "path_names": route.path_names,
        "total_distance_m": route.total_distance_m,
        "accumulated_risk_cost": route.accumulated_risk_cost,
        "is_safe": route.is_safe,
        "navigational_steps": route.navigational_steps,
        "hazards_avoided": route.hazards_avoided,
    }


@router.post("/routing/hazards", tags=["routing"])
async def update_hazard(payload: dict):
    """Dynamically registers or updates hazard conditions at a specific floor node."""
    from routing.graph_router import graph_router
    node_id = payload.get("node_id", "N-101")
    has_fire = bool(payload.get("has_fire", False))
    has_smoke = bool(payload.get("has_smoke", False))
    human_count = int(payload.get("human_count", 0))

    graph_router.update_node_hazard(
        node_id=node_id,
        has_fire=has_fire,
        has_smoke=has_smoke,
        human_count=human_count,
    )
    return {
        "status": "updated",
        "node_id": node_id,
        "active_hazards": len(graph_router.active_hazards),
    }


@router.delete("/routing/hazards", tags=["routing"])
async def clear_hazards():
    """Resets all active hazard states and restores default routing graph weights."""
    from routing.graph_router import graph_router
    graph_router.clear_all_hazards()
    return {"status": "cleared", "active_hazards": 0}


@router.get("/routing/tactical-brief/{node_id}", tags=["routing"])
async def get_tactical_brief(node_id: str, fire: bool = False, smoke: bool = False, victims: int = 0):
    """Generates an end-to-end Tactical Rescue Brief for the specified floor location."""
    from rag.tactical_assessor import tactical_assessor
    brief = await tactical_assessor.generate_tactical_brief(
        origin_node_id=node_id,
        detected_victims_count=victims,
        fire_detected=fire,
        smoke_detected=smoke,
    )
    return brief.model_dump()



def register_mobile_ws_route(app, path: str) -> None:
    """Registers the mobile WebSocket ingestion route on the given FastAPI app."""

    @app.websocket(path)
    async def mobile_ws_endpoint(websocket: WebSocket):  # noqa: ANN001
        gateway = websocket.app.state.mobile_gateway
        await gateway.listen(websocket)


def register_dashboard_ws_route(app, path: str = "/ws/dashboard") -> None:
    """
    Registers the read-only dashboard broadcast WebSocket route. Frontend
    monitoring consoles connect here to receive live arduino_event,
    mobile_event, llm_event, arduino_status, and mobile_status messages.
    """

    @app.websocket(path)
    async def dashboard_ws_endpoint(websocket: WebSocket):  # noqa: ANN001
        await dashboard_broadcaster.listen(websocket)
