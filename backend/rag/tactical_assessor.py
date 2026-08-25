"""
Tactical Risk Assessor & Rescue Brief Generator for VyapaarAI / EmergencyResQ.

Fuses dynamic Dijkstra evacuation routing, real-time YOLO hazard detections (human, fire, smoke),
HazMat room proximity, and NFPA/Life Safety RAG knowledge into structured, actionable natural language
rescue briefs for Incident Commanders and First Responders via Ollama (llama3.2 / phi3 / gemma3).
"""

from __future__ import annotations

import json
from typing import Any
from pydantic import BaseModel, Field

from llm.ollama_client import ollama_client
from rag.retriever import rag_retriever
from rag.vector_store import vector_store
from routing.graph_router import EvacuationRoute, graph_router
from utils.json_utils import safe_extract_json
from utils.logger import get_logger


logger = get_logger(__name__)


class VictimLocation(BaseModel):
    node_id: str
    location_name: str
    count: int = 1
    triage_priority: str = "HIGH"  # IMMEDIATE, HIGH, MEDIUM, SHELTERED


class TacticalRescueBrief(BaseModel):
    """Structured tactical rescue briefing contract."""

    incident_summary: str = Field(description="One-to-two sentence incident brief for command operators")
    severity_level: str = Field(description="One of: SAFE | MODERATE_ALERT | CRITICAL_HAZARD | EVACUATE_IMMEDIATE")
    trapped_victims_summary: list[VictimLocation] = Field(default_factory=list)
    evacuation_destination: str = Field(default="", description="Designated safe exit name")
    evacuation_steps: list[str] = Field(default_factory=list, description="Step-by-step navigation instructions")
    hazmat_warnings: list[str] = Field(default_factory=list, description="HazMat cautions (batteries, chemicals)")
    first_responder_directives: list[str] = Field(default_factory=list, description="Actionable orders for fire/rescue crews")
    shelter_in_place_required: bool = False
    confidence: float = 0.95


TACTICAL_PROMPT_TEMPLATE = """=== INCIDENT COMMAND SYSTEM (ICS) TACTICAL EVALUATOR ===
You are the Tactical AI Emergency Coordinator at the ResQ Fog Command Node.
Analyze the live sensor inputs, dynamic Dijkstra routing results, and retrieved safety regulations below to construct a structured rescue directive.

=== LIVE HAZARD TOPOLOGY ===
{topology_summary}

=== DIJKSTRA COMPUTED EVACUATION ROUTE ===
{routing_summary}

=== RETRIEVED SAFETY & HAZMAT KNOWLEDGE (RAG) ===
{rag_knowledge}

=== REQUIRED JSON OUTPUT SCHEMA ===
You MUST respond with ONLY valid JSON matching this schema:
{{
  "incident_summary": "string - clear tactical brief of the active situation",
  "severity_level": "one of: SAFE | MODERATE_ALERT | CRITICAL_HAZARD | EVACUATE_IMMEDIATE",
  "trapped_victims_summary": [
    {{
      "node_id": "string",
      "location_name": "string",
      "count": 1,
      "triage_priority": "IMMEDIATE | HIGH | MEDIUM"
    }}
  ],
  "evacuation_destination": "string - designated exit name",
  "evacuation_steps": ["list of strings with step-by-step egress directions"],
  "hazmat_warnings": ["list of strings detailing chemical/electrical HazMat warnings if applicable"],
  "first_responder_directives": ["list of actionable directives for firefighters and rescue teams"],
  "shelter_in_place_required": false,
  "confidence": 0.95
}}
"""


class TacticalRiskAssessor:
    """Coordinates RAG retrieval, route synthesis, and SLM rescue brief generation."""

    def __init__(self):
        self.router = graph_router

    def _retrieve_relevant_knowledge(self, query_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Queries ChromaDB for NFPA and HazMat response procedures."""
        try:
            results = vector_store.query(query_text=query_text, top_k=top_k)
            return results
        except Exception as exc:
            logger.warning("RAG retrieval failed (using fallback rules): {}", exc)
            return []


    async def generate_tactical_brief(
        self,
        origin_node_id: str,
        detected_victims_count: int = 0,
        fire_detected: bool = False,
        smoke_detected: bool = False,
    ) -> TacticalRescueBrief:
        """
        Generates an end-to-end tactical rescue plan for an active mobile edge node event.
        """
        # 1. Update graph with active hazards
        if fire_detected or smoke_detected or detected_victims_count > 0:
            self.router.update_node_hazard(
                node_id=origin_node_id,
                has_fire=fire_detected,
                has_smoke=smoke_detected,
                human_count=detected_victims_count,
            )

        # 2. Compute dynamic Dijkstra path
        route: EvacuationRoute | None = self.router.find_safest_evacuation_path(origin_node_id)

        # 3. Retrieve relevant RAG knowledge
        search_query = f"emergency evacuation {origin_node_id}"
        if fire_detected:
            search_query += " fire smoke hazard suppression"
        # Check if adjacent to HazMat zones
        if origin_node_id in ["N-102", "N-103", "N-105", "N-106"]:
            search_query += " lithium battery flammable chemical HazMat"

        retrieved_docs = self._retrieve_relevant_knowledge(search_query, top_k=3)
        rag_text = "\n\n".join(
            [f"[{d.get('metadata', {}).get('category', 'general')}] {d['text']}" for d in retrieved_docs]
        ) or "Standard building emergency procedures apply."

        # 4. Format topology summary
        topology_state = self.router.get_topology_state()
        hazards_list = [
            f"Node {n['id']} ({n['name']}): Fire={n['hazard']['has_fire']}, Smoke={n['hazard']['has_smoke']}, Victims={n['hazard']['human_count']}"
            for n in topology_state["nodes"]
            if n["hazard"] and (n["hazard"]["has_fire"] or n["hazard"]["has_smoke"] or n["hazard"]["human_count"] > 0)
        ]
        topology_summary = (
            f"Active Hazards Count: {len(hazards_list)}\n" + ("\n".join(hazards_list) if hazards_list else "No active hazards detected.")
        )

        # 5. Format routing summary
        if route:
            routing_summary = (
                f"Origin: {route.start_name} ({route.start_node})\n"
                f"Destination Exit: {route.destination_name} ({route.destination_node})\n"
                f"Total Distance: {route.total_distance_m}m\n"
                f"Path: {' -> '.join(route.path_names)}\n"
                f"Safe Route Available: {route.is_safe}\n"
                f"Turn-by-turn Directions:\n" + "\n".join(f"  - {step}" for step in route.navigational_steps)
            )
        else:
            routing_summary = "No routing path available."

        # 6. Build prompt for Ollama
        prompt = TACTICAL_PROMPT_TEMPLATE.format(
            topology_summary=topology_summary,
            routing_summary=routing_summary,
            rag_knowledge=rag_text,
        )

        # 7. Query Ollama (with deterministic fallback if Ollama is not running)
        try:
            raw_response = await ollama_client.generate(prompt)
            parsed = safe_extract_json(raw_response)
            if parsed:
                return TacticalRescueBrief(**parsed)
            return self._build_deterministic_brief(origin_node_id, route, fire_detected, smoke_detected, detected_victims_count)

        except Exception as exc:
            logger.warning("Ollama generation/parsing failed ({}). Synthesizing deterministic tactical brief.", exc)
            return self._build_deterministic_brief(origin_node_id, route, fire_detected, smoke_detected, detected_victims_count)

    def _build_deterministic_brief(
        self,
        origin_node_id: str,
        route: EvacuationRoute | None,
        fire_detected: bool,
        smoke_detected: bool,
        victim_count: int,
    ) -> TacticalRescueBrief:
        """Deterministic safety brief builder when offline LLM is unassisted."""
        origin_meta = self.router.nodes_meta.get(origin_node_id)
        origin_name = origin_meta.name if origin_meta else origin_node_id

        severity = "SAFE"
        if fire_detected:
            severity = "EVACUATE_IMMEDIATE"
        elif smoke_detected or victim_count > 0:
            severity = "CRITICAL_HAZARD"

        victims = []
        if victim_count > 0:
            victims.append(
                VictimLocation(
                    node_id=origin_node_id,
                    location_name=origin_name,
                    count=victim_count,
                    triage_priority="IMMEDIATE" if fire_detected else "HIGH",
                )
            )

        hazmat_warnings = []
        if origin_node_id in ["N-102", "N-103", "N-104", "N-105"]:
            hazmat_warnings.append(
                "CAUTION: Adjacent to Room 103 (UPS Battery Room). Lithium-ion explosion and toxic HF gas hazard. Do NOT use water."
            )

        if origin_node_id in ["N-105", "N-106"]:
            hazmat_warnings.append(
                "CAUTION: Adjacent to Room 106 (Chemical Storage). Class 3 flammable solvent vapors. Full SCBA gear required."
            )

        directives = []
        if fire_detected:
            directives.append(f"Deploy emergency response team immediately to {origin_name}.")
            directives.append("Sound building-wide evacuation alarms (NFPA 72 compliant).")
            if route and route.is_safe:
                directives.append(f"Direct fleeing occupants along Dijkstra egress route toward {route.destination_name}.")
            else:
                directives.append("Sector exits blocked: Instruct occupants to seal doors and execute SHELTER-IN-PLACE.")
        elif victim_count > 0:
            directives.append(f"Send extraction team to {origin_name} to assist {victim_count} trapped person(s).")
        else:
            directives.append("Maintain situational monitoring. All corridors clear.")

        return TacticalRescueBrief(
            incident_summary=f"Disaster ResQ Alert: {severity} situation at {origin_name}. {'Active flame detected.' if fire_detected else ''} {'Victims identified.' if victim_count else ''}".strip(),
            severity_level=severity,
            trapped_victims_summary=victims,
            evacuation_destination=route.destination_name if route else "None",
            evacuation_steps=route.navigational_steps if route else ["No safe route available."],
            hazmat_warnings=hazmat_warnings,
            first_responder_directives=directives,
            shelter_in_place_required=bool(route and not route.is_safe),
            confidence=0.95,
        )


# Process-wide singleton instance
tactical_assessor = TacticalRiskAssessor()
