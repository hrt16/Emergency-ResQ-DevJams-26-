"""
Orchestration Pipeline — the beating heart of the system.

Consumes Arduino sensor readings and mobile AI payloads from their
respective asyncio.Queues, fuses them, retrieves RAG context, builds a
prompt, queries the LLM, validates its output, runs the decision engine,
persists the incident, and updates rolling memory.

Flow:
  Arduino Queue ─┐
                 ├─▶ Fusion Engine ─▶ Event Detector ─▶ Memory ─▶ RAG ─▶
  Mobile Queue  ─┘   Prompt Builder ─▶ LLM ─▶ Validator ─▶ Decision Engine
                     ─▶ Action Engine ─▶ Incident Logger
"""

from __future__ import annotations

import asyncio
import time

from arduino.serial_manager import ArduinoSerialManager
from database.incident_repository import IncidentRepository
from fusion.fusion_engine import FusionEngine
from memory.memory_store import memory_store
from models.arduino_models import ArduinoSensorReading
from models.context_models import FusedContext
from models.incident_models import IncidentCreate
from models.mobile_models import MobileAIPayload
from prompts.prompt_builder import prompt_builder
from rag.retriever import rag_retriever
from rag.tactical_assessor import tactical_assessor
from realtime.broadcaster import dashboard_broadcaster
from routing.graph_router import graph_router
from services.action_engine import ActionEngine
from services.decision_engine import DecisionEngine
from services.event_detector import EventDetector
from llm.response_validator import llm_response_validator
from utils.logger import get_logger

logger = get_logger(__name__)



class SafetyPipeline:
    """Coordinates the end-to-end sensor-to-action safety reasoning loop."""

    def __init__(self, serial_manager: ArduinoSerialManager | None = None):
        self.arduino_queue: asyncio.Queue[ArduinoSensorReading] | None = (
            serial_manager.reading_queue if serial_manager else None
        )
        self.mobile_queue: asyncio.Queue[MobileAIPayload] = asyncio.Queue()

        self.serial_manager = serial_manager
        self.fusion_engine = FusionEngine()
        self.event_detector = EventDetector()
        self.action_engine = ActionEngine(serial_manager) if serial_manager else None
        self.decision_engine = DecisionEngine(self.action_engine) if self.action_engine else None
        self.incident_repo = IncidentRepository()

        self._latest_sensor: ArduinoSensorReading | None = None
        self._latest_mobile: MobileAIPayload | None = None

        self._running = False
        self._tasks: list[asyncio.Task] = []

    async def start(self) -> None:
        self._running = True
        self._tasks = [
            asyncio.create_task(self._consume_mobile(), name="pipeline-mobile-consumer"),
        ]
        if self.arduino_queue:
            self._tasks.append(
                asyncio.create_task(self._consume_arduino(), name="pipeline-arduino-consumer")
            )
        logger.info("Safety pipeline started (Mobile Edge AI active)")


    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        logger.info("Safety pipeline stopped")

    # ------------------------------------------------------------------
    # Queue consumers — update latest state, then always re-fuse so every
    # new frame (from either source) triggers a fresh reasoning cycle.
    # ------------------------------------------------------------------

    async def _consume_arduino(self) -> None:
        while self._running:
            reading = await self.arduino_queue.get()
            self._latest_sensor = reading
            await self._on_new_frame()

    async def _consume_mobile(self) -> None:
        while self._running:
            payload = await self.mobile_queue.get()
            self._latest_mobile = payload
            await self._on_new_frame()

    # ------------------------------------------------------------------
    # Core reasoning cycle
    # ------------------------------------------------------------------

    async def _on_new_frame(self) -> None:
        try:
            # 1. Update dynamic graph hazard status if mobile node reported hazards
            if self._latest_mobile:
                m = self._latest_mobile
                graph_router.update_node_hazard(
                    node_id=m.node_id,
                    has_fire=m.fire_detected,
                    has_smoke=m.smoke_detected,
                    human_count=m.person_count,
                    confidence=m.detection_confidence or 0.9,
                )

            # 2. Compute dynamic evacuation route from current active node
            active_node = self._latest_mobile.node_id if self._latest_mobile else "N-101"
            route = graph_router.find_safest_evacuation_path(active_node)
            routing_plan_dict = {
                "origin_node": active_node,
                "destination_node": route.destination_node if route else "None",
                "destination_name": route.destination_name if route else "None",
                "path": route.path if route else [],
                "path_names": route.path_names if route else [],
                "total_distance_m": route.total_distance_m if route else 0.0,
                "is_safe": route.is_safe if route else False,
                "navigational_steps": route.navigational_steps if route else [],
                "hazards_avoided": route.hazards_avoided if route else [],
            } if route else None

            # 3. Broadcast live routing update to operators
            if routing_plan_dict:
                await dashboard_broadcaster.emit("routing_event", {
                    "routing_plan": routing_plan_dict,
                    "topology": graph_router.get_topology_state(),
                })

            # 4. Build multimodal fused context
            context = self.fusion_engine.build_context(
                sensor_reading=self._latest_sensor,
                mobile_payload=self._latest_mobile,
                device_health=self.serial_manager.health,
            )
            context.routing_plan = routing_plan_dict
            memory_store.update_context(context)

            if not self.event_detector.is_noteworthy(context):
                return  # nothing dangerous or unusual — skip expensive LLM/RAG cycle

            await self._run_reasoning_cycle(context)

        except Exception as exc:  # noqa: BLE001 - pipeline must never crash the loop
            logger.exception("Pipeline error while processing new frame: {}", exc)

    async def _run_reasoning_cycle(self, context: FusedContext) -> None:
        cycle_start = time.perf_counter()

        retrieved_docs = rag_retriever.retrieve(context)

        prompt_start = time.perf_counter()
        prompt = prompt_builder.build(
            context=context,
            memory_snapshot=memory_store.as_prompt_dict(),
            retrieved_docs=retrieved_docs,
        )
        prompt_time_ms = (time.perf_counter() - prompt_start) * 1000

        llm_start = time.perf_counter()
        validation_result = await llm_response_validator.generate_validated(prompt)
        llm_time_ms = (time.perf_counter() - llm_start) * 1000

        llm_response = validation_result.response
        total_time_ms = (time.perf_counter() - cycle_start) * 1000

        # Generate tactical rescue brief fusing Dijkstra route and HazMat RAG
        origin_node = context.mobile_payload.node_id if context.mobile_payload else "N-101"
        fire_flag = bool(context.mobile_payload and context.mobile_payload.fire_detected)
        smoke_flag = bool(context.mobile_payload and context.mobile_payload.smoke_detected)
        victim_count = context.mobile_payload.person_count if context.mobile_payload else 0

        tactical_brief = await tactical_assessor.generate_tactical_brief(
            origin_node_id=origin_node,
            detected_victims_count=victim_count,
            fire_detected=fire_flag,
            smoke_detected=smoke_flag,
        )

        memory_store.record_llm_response(context, llm_response)

        actions_taken = (
            await self.decision_engine.evaluate_and_act(context, llm_response)
            if self.decision_engine
            else {"alert_triggered": bool(llm_response.alert_required), "arduino_command": None}
        )


        await dashboard_broadcaster.emit(
            "llm_event",
            {
                "context_id": context.context_id,
                "prompt": prompt,
                "context": {
                    "sensor_reading": (
                        context.sensor_reading.model_dump(exclude={"raw"}, mode="json")
                        if context.sensor_reading
                        else None
                    ),
                    "mobile_payload": (
                        context.mobile_payload.model_dump(exclude={"raw"}, mode="json")
                        if context.mobile_payload
                        else None
                    ),
                    "risk": context.risk.model_dump(mode="json"),
                    "triggered_flags": context.triggered_flags,
                    "routing_plan": context.routing_plan,
                    "retrieved_documents": [
                        {"category": d.get("metadata", {}).get("category", "general"), "text": d["text"]}
                        for d in retrieved_docs
                    ],
                },
                "raw_response": validation_result.raw_text,
                "llm_response": llm_response.model_dump(mode="json"),
                "tactical_brief": tactical_brief.model_dump(mode="json"),
                "decision": {
                    "risk_level": llm_response.risk_level.value,
                    "alert_required": llm_response.alert_required,
                    "fall_detected": bool(
                        context.mobile_payload and context.mobile_payload.fall_detected
                    ),
                    "fire_detected": fire_flag,
                    "smoke_detected": smoke_flag,
                    "unsafe_environment": context.risk.environmental_risk >= 0.5,
                    "high_gas_level": bool(
                        context.sensor_reading and context.sensor_reading.gas_detected
                    ),
                    "emergency": llm_response.risk_level.value == "critical" or fire_flag,
                    "normal_situation": llm_response.risk_level.value == "safe" and not fire_flag,
                },
                "timing": {
                    "prompt_generation_ms": round(prompt_time_ms, 2),
                    "llm_response_ms": round(llm_time_ms, 2),
                    "total_ms": round(total_time_ms, 2),
                },
                "confidence": llm_response.confidence,
                "validation": {
                    "success": validation_result.success,
                    "attempts": validation_result.attempts,
                    "error": validation_result.error,
                },
                "actions_taken": actions_taken,
            },
        )

        if actions_taken.get("alert_triggered") or fire_flag:
            await self._log_incident(context, llm_response, retrieved_docs, actions_taken)


    async def _log_incident(
        self,
        context: FusedContext,
        llm_response,
        retrieved_docs: list[dict],
        actions_taken: dict,
    ) -> None:
        incident_data = IncidentCreate(
            context_id=context.context_id,
            sensor_json=context.sensor_reading.model_dump(mode="json") if context.sensor_reading else None,
            mobile_json=context.mobile_payload.model_dump(mode="json") if context.mobile_payload else None,
            llm_response_json=llm_response.model_dump(mode="json"),
            retrieved_documents_json=[
                {"text": d["text"], "metadata": d["metadata"]} for d in retrieved_docs
            ],
            actions_taken_json=actions_taken,
            risk_score=context.risk.overall_risk,
            risk_level=llm_response.risk_level.value,
            alert_required=llm_response.alert_required,
            resolution_status="open",
            timestamp=context.timestamp,
        )
        await self.incident_repo.create_incident(incident_data)
