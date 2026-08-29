"""
Ollama + RAG Emergency Decision Engine for VyapaarAI / EmergencyResQ.

Synthesizes real-time edge telemetry, dynamic Dijkstra graph routing,
spatial floor map context, and NFPA / HazMat RAG procedures into structured
evacuation directives and tactical rescue warnings.
"""

from __future__ import annotations

import json
from typing import Any
from pydantic import BaseModel, Field

from llm.ollama_client import ollama_client
from rag.floor_map_db import floor_map_db
from rag.vector_store import vector_store
from routing.graph_router import EvacuationRoute, graph_router
from utils.json_utils import safe_extract_json
from utils.logger import get_logger

logger = get_logger(__name__)


class EvacuationDirectiveOutput(BaseModel):
    warning_level: str = Field(default="ALL_CLEAR", description="One of: RED_ALERT | YELLOW_ALERT | ALL_CLEAR")
    rescue_path: list[str] = Field(default_factory=list, description="Ordered list of safe nodes/rooms to destination exit")
    actionable_instructions: str = Field(default="", description="Clear, high-priority natural language escape/rescue command")
    trapped_occupants_count: int = 0
    destination_exit: str = ""
    hazmat_alert: str | None = None
    confidence: float = 0.95


EMERGENCY_LLM_PROMPT = """=== EMERGENCY COMMAND & TACTICAL EVACUATION SYSTEM ===
You are the Tactical AI Emergency Coordinator at the edge control node.
Analyze the live sensor inputs, dynamic Dijkstra routing results, and retrieved safety regulations to produce a structured evacuation directive.

=== LIVE HAZARD CONDITIONS ===
- Active Node: {active_node} ({active_node_name})
- Fire Detected: {fire_detected}
- Smoke Detected: {smoke_detected}
- Trapped Humans Count: {human_count}

=== DIJKSTRA COMPUTED SAFE PATH ===
- Destination Exit: {destination_exit}
- Evacuation Route: {route_path}
- Total Distance: {route_distance} meters
- Hazards Avoided: {hazards_avoided}

=== RETRIEVED RAG SAFETY & HAZMAT PROCEDURES ===
{rag_knowledge}

=== REQUIRED JSON OUTPUT FORMAT ===
You MUST respond with ONLY valid JSON matching this exact schema:
{{
  "warning_level": "RED_ALERT" or "YELLOW_ALERT" or "ALL_CLEAR",
  "rescue_path": ["list", "of", "node_names", "or", "ids"],
  "actionable_instructions": "Short, authoritative command on which corridor/exit to take and what hazards to avoid.",
  "trapped_occupants_count": {human_count},
  "destination_exit": "{destination_exit}"
}}
"""


class EmergencyDecisionEngine:
    """Evaluates emergency telemetry and produces structured evacuation directives via Ollama + RAG."""

    def __init__(self):
        self.router = graph_router

    async def evaluate_emergency(
        self,
        node_id: str = "N-104",
        human_count: int = 0,
        fire_detected: bool = False,
        smoke_detected: bool = False,
        use_llm: bool = True,
    ) -> EvacuationDirectiveOutput:
        """
        Main decision loop for live edge frame telemetry.
        Calculates dynamic Dijkstra path and generates structured evacuation instructions.
        """
        # 1. Update dynamic graph with latest edge detections
        self.router.update_node_hazard(
            node_id=node_id,
            has_fire=fire_detected,
            has_smoke=smoke_detected,
            human_count=human_count,
        )

        # 2. Compute dynamic shortest evacuation path
        route: EvacuationRoute | None = self.router.find_safest_evacuation_path(node_id)

        # Determine Warning Level
        warning_level = "ALL_CLEAR"
        if fire_detected or (route and route.hazards_avoided):
            warning_level = "RED_ALERT"
        elif smoke_detected or human_count > 0:
            warning_level = "YELLOW_ALERT"

        dest_name = route.destination_name if route else "Nearest Safe Zone"
        route_path_names = route.path_names if route else [node_id]

        # 3. Retrieve RAG floor context and HazMat procedures
        rag_query = f"emergency evacuation route from {node_id}"
        if fire_detected:
            rag_query += " fire combustion suppression"
        if smoke_detected:
            rag_query += " smoke obscuration ventilation"

        rag_results = floor_map_db.query_floor_context(rag_query, active_node_id=node_id, top_k=2)
        rag_text = "\n".join([f"- {r['text']}" for r in rag_results]) if rag_results else "Standard building egress."

        # 4. Attempt Local SLM (Ollama) generation
        if use_llm and (fire_detected or smoke_detected or human_count > 0):
            prompt = EMERGENCY_LLM_PROMPT.format(
                active_node=node_id,
                active_node_name=route.start_name if route else node_id,
                fire_detected="YES" if fire_detected else "NO",
                smoke_detected="YES" if smoke_detected else "NO",
                human_count=human_count,
                destination_exit=dest_name,
                route_path=" ➔ ".join(route_path_names),
                route_distance=f"{route.total_distance_m:.1f}" if route else "0.0",
                hazards_avoided=", ".join(route.hazards_avoided) if (route and route.hazards_avoided) else "None",
                rag_knowledge=rag_text,
            )

            try:
                raw_response = await ollama_client.generate(prompt=prompt)
                parsed = safe_extract_json(raw_response)
                if parsed and "actionable_instructions" in parsed:
                    return EvacuationDirectiveOutput(
                        warning_level=parsed.get("warning_level", warning_level),
                        rescue_path=parsed.get("rescue_path", route_path_names),
                        actionable_instructions=parsed.get("actionable_instructions", ""),
                        trapped_occupants_count=int(parsed.get("trapped_occupants_count", human_count)),
                        destination_exit=parsed.get("destination_exit", dest_name),
                    )
            except Exception as exc:
                logger.debug("Ollama inference bypassed, using deterministic tactical engine: {}", exc)

        # 5. Deterministic High-Speed Fallback Engine (< 5ms response time)
        return self._deterministic_evacuation_directive(
            node_id=node_id,
            route=route,
            human_count=human_count,
            fire_detected=fire_detected,
            smoke_detected=smoke_detected,
            warning_level=warning_level,
            dest_name=dest_name,
            route_path_names=route_path_names,
        )

    def _deterministic_evacuation_directive(
        self,
        node_id: str,
        route: EvacuationRoute | None,
        human_count: int,
        fire_detected: bool,
        smoke_detected: bool,
        warning_level: str,
        dest_name: str,
        route_path_names: list[str],
    ) -> EvacuationDirectiveOutput:
        """Instant deterministic emergency reasoning rule-engine."""
        if not route:
            return EvacuationDirectiveOutput(
                warning_level="RED_ALERT",
                rescue_path=[node_id],
                actionable_instructions=f"SHELTER IN PLACE at {node_id}. All exit pathways currently blocked by hazards. Seal doors and wait for extraction.",
                trapped_occupants_count=human_count,
                destination_exit="Sheltered in Place",
            )

        avoided_str = f" Avoid {', '.join(route.hazards_avoided)}." if route.hazards_avoided else ""
        if fire_detected:
            instructions = (
                f"CRITICAL: Fire detected in active zone. Evacuate immediately via {route_path_names[1] if len(route_path_names) > 1 else 'corridor'} "
                f"towards {dest_name}.{avoided_str}"
            )
        elif smoke_detected:
            instructions = (
                f"WARNING: Smoke condition detected. Stay low beneath smoke layer and proceed to {dest_name} "
                f"via {route_path_names[1] if len(route_path_names) > 1 else 'corridor'}."
            )
        elif human_count > 0:
            instructions = (
                f"{human_count} occupant(s) detected. Guide individuals along clear corridor towards {dest_name}."
            )
        else:
            instructions = f"Zone clear. Evacuation path to {dest_name} is open and unobstructed."

        return EvacuationDirectiveOutput(
            warning_level=warning_level,
            rescue_path=route_path_names,
            actionable_instructions=instructions,
            trapped_occupants_count=human_count,
            destination_exit=dest_name,
        )


# Global singleton instance
emergency_decision_engine = EmergencyDecisionEngine()
