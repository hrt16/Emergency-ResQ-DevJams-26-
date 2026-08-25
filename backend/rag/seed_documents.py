"""
Seed knowledge base documents for the RAG store: general fire safety,
gas leak response, fall response, industrial safety practices, and sensor
documentation. In production, replace/extend these with real SOP manuals,
regulatory documents, and organization-specific procedures.

Run this module directly (`python -m rag.seed_documents`) to populate the
ChromaDB collection on first setup.
"""

from __future__ import annotations

from rag.vector_store import vector_store
from utils.logger import get_logger

logger = get_logger(__name__)


SEED_DOCUMENTS: list[dict] = [
    {
        "category": "fire_safety",
        "text": (
            "If smoke or flame is detected, immediately assess whether it is localized "
            "or spreading. Activate audible alarms, alert occupants, and if temperature "
            "readings exceed 60C alongside smoke, treat as high risk of active fire. "
            "Evacuate the area, do not use elevators, and contact emergency services. "
            "Small contained smoke sources (e.g. cooking) may be lower risk but should "
            "still be monitored closely for escalation."
        ),
    },
    {
        "category": "fire_safety",
        "text": (
            "Rate of temperature increase is often a better fire indicator than absolute "
            "temperature alone. A rapid rise of more than 10C within a short window, "
            "combined with smoke or gas detection, strongly suggests active combustion "
            "and should trigger an immediate high-risk classification."
        ),
    },
    {
        "category": "gas_safety",
        "text": (
            "Combustible gas concentrations above 500 ppm indicate a significant leak risk. "
            "Ventilate the area immediately, eliminate ignition sources (avoid triggering "
            "electrical relays or motors in the affected zone), and evacuate if levels "
            "continue to rise. Gas detection combined with flame detection should always "
            "be treated as critical risk."
        ),
    },
    {
        "category": "fall_detection",
        "text": (
            "When a fall is detected with high confidence (above 0.7) and is followed by "
            "an extended period of no motion, treat this as a potential injury event "
            "requiring immediate attention, especially for elderly or lone occupants. "
            "Attempt to verify via audio/visual cues if available, and escalate to an "
            "alert if no response is confirmed within a short window."
        ),
    },
    {
        "category": "first_aid",
        "text": (
            "For suspected falls resulting in injury, do not attempt to move the person "
            "unless they are in immediate danger (e.g. fire, gas). Keep the person still, "
            "check responsiveness, and prioritize contacting emergency medical services. "
            "Monitor breathing and consciousness while waiting for help to arrive."
        ),
    },
    {
        "category": "industrial_safety",
        "text": (
            "Proximity sensors reporting distances under 15cm near moving machinery or "
            "vehicles indicate a collision hazard. Combined with high-speed motion "
            "readings from mobile sensors, this should be classified as an immediate "
            "physical safety risk requiring an audible warning and, where possible, "
            "automatic equipment shutdown via relay control."
        ),
    },
    {
        "category": "sensor_documentation",
        "text": (
            "The Arduino Uno reports temperature in Celsius, humidity as relative humidity "
            "percentage, gas concentration in parts-per-million (ppm) where available, and "
            "boolean flags for smoke, flame, motion, and vibration detection. Distance "
            "readings come from an ultrasonic sensor in centimeters. Light level is a raw "
            "ambient light reading. Missing fields should be treated as 'sensor unavailable', "
            "not as a safe/negative reading."
        ),
    },
    {
        "category": "sensor_documentation",
        "text": (
            "The mobile application provides camera-based AI detections including person "
            "presence, fall detection with a confidence score, pose keypoints, depth "
            "estimation, and IMU (accelerometer/gyroscope) readings. Motion speed is "
            "derived from frame-to-frame displacement and GPS/orientation data when "
            "available. Detection confidence below 0.4 should be treated as low reliability."
        ),
    },
    {
        "category": "escalation_policy",
        "text": (
            "Escalate to a critical alert and trigger the Arduino buzzer whenever overall "
            "computed risk exceeds the critical threshold, or when two or more independent "
            "hazard categories (environmental, human, motion) are simultaneously elevated, "
            "even if none individually crosses the critical threshold alone, since combined "
            "hazards compound real-world danger."
        ),
    },
    {
        "category": "vibration_safety",
        "text": (
            "Unexpected vibration combined with motion in an otherwise static environment "
            "(e.g. unattended machinery, storage racks) may indicate structural instability, "
            "equipment malfunction, or seismic activity. Investigate promptly, and treat "
            "sustained vibration over multiple consecutive readings as elevated risk."
        ),
    },
]


def seed_knowledge_base() -> None:
    """Insert seed documents into the vector store if not already populated."""
    existing_count = vector_store.count()
    if existing_count > 0:
        logger.info("Vector store already has {} documents; skipping seed.", existing_count)
        return

    texts = [d["text"] for d in SEED_DOCUMENTS]
    metadatas = [{"category": d["category"]} for d in SEED_DOCUMENTS]
    vector_store.add_documents(texts=texts, metadatas=metadatas)
    logger.success("Seeded {} knowledge documents into RAG store.", len(texts))


if __name__ == "__main__":
    seed_knowledge_base()
