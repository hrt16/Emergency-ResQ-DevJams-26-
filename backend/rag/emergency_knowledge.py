"""
Emergency and Disaster Response Knowledge Base for RAG.

Covers NFPA safety codes, HazMat incident containment protocols, building blueprint
structural specs, and tactical rescue guidelines for first responders and incident commanders.
"""

from __future__ import annotations

from rag.vector_store import vector_store
from utils.logger import get_logger

logger = get_logger(__name__)

EMERGENCY_KNOWLEDGE_DOCUMENTS: list[dict] = [
    {
        "category": "nfpa_101_life_safety",
        "title": "NFPA 101: Emergency Egress and Corridor Travel",
        "text": (
            "NFPA 101 Life Safety Code mandates that all emergency egress corridors maintain "
            "an unobstructed clear width of at least 44 inches (1.12m). The maximum travel distance "
            "from any point in a commercial or retail occupancy to the nearest designated emergency "
            "exit shall not exceed 200 feet (61 meters) in non-sprinklered buildings, or 250 feet (76m) "
            "in fully sprinklered facilities. Fire barrier doors in stairwells must remain closed "
            "to prevent the stack effect and smoke infiltration across vertical floors."
        ),
    },
    {
        "category": "nfpa_72_fire_alarm",
        "title": "NFPA 72: Fire Alarm and Notification Standards",
        "text": (
            "NFPA 72 specifies that audible emergency evacuation signals must produce a sound level "
            "at least 15 dBA above average ambient sound or 5 dBA above maximum ambient sound. "
            "When YOLO camera AI or environmental sensors detect active fire or heavy smoke, immediate "
            "strobe and buzzer activation is required. Smoke obscuration exceeding 3.0% per foot "
            "indicates hazardous visibility loss and warrants instantaneous area evacuation rerouting."
        ),
    },
    {
        "category": "hazmat_protocol",
        "title": "HazMat Protocol: Room 103 (Lithium Batteries and High Voltage UPS)",
        "text": (
            "HAZMAT ZONE ROOM 103: Contains high-capacity lithium-ion battery banks and 480V UPS racks. "
            "DANGER: Thermal runaway generates toxic hydrogen fluoride (HF) and flammable hydrogen gases. "
            "FIRE SUPPRESSION PROTOCOL: Direct high-pressure water stream onto energized batteries is strictly "
            "prohibited due to electrocution and explosive reignition hazards. Responders must utilize dry chemical, "
            "CO2, or clean gaseous agent (Novec 1230 / FM-200) flooding. Maintain at least 10m perimeter isolation."
        ),
    },
    {
        "category": "hazmat_protocol",
        "title": "HazMat Protocol: Room 106 (Class 3 Flammable Solvents)",
        "text": (
            "HAZMAT ZONE ROOM 106: Contains approximately 150 liters of Class 3 flammable liquids including "
            "acetone, ethanol, and industrial cleaning solvents. Vapors are heavier than air and collect near "
            "floor level, creating an explosive atmosphere. In the event of nearby fire (Corridor Junction N-105), "
            "evacuation routes must immediately divert all personnel away from N-106. Responders must wear Full "
            "Turnout Gear with Self-Contained Breathing Apparatus (SCBA) and apply alcohol-resistant aqueous film-forming foam (AR-AFFF)."
        ),
    },
    {
        "category": "tactical_evacuation",
        "title": "Tactical Evacuation: Dynamic Rerouting & Corridor Compromise",
        "text": (
            "When a dynamic Dijkstra graph detects fire or smoke blockage at Corridor Alpha (N-102 or N-105), "
            "the primary entrance (N-101) becomes impassable for occupants in the rear section. Occupants on Floor 1 "
            "must be rerouted East toward Emergency Exit Stairwell (N-107) or West to Rear Loading Bay Exit (N-109). "
            "If all exits from a sector are blocked by active flame, occupants must execute SHELTER-IN-PLACE: seal door "
            "crevices with wet cloth, remain low to avoid thermal ceiling layers, and signal rescuers at exterior windows."
        ),
    },
    {
        "category": "tactical_rescue",
        "title": "Tactical Search & Rescue: Trapped Victim Triage",
        "text": (
            "Search and rescue teams must prioritize rooms with confirmed human presence detected via edge vision nodes. "
            "Victims detected near retail storefronts (N-104) or offices (N-203) should be extracted using the computed "
            "safest shortest path. First responders should confirm building graph egress before entry and carry portable "
            "air packs for victim extraction through smoke-contaminated transition zones."
        ),
    },
    {
        "category": "building_blueprint",
        "title": "Building Specifications: Vyapaar Complex Layout",
        "text": (
            "Vyapaar Complex consists of 2 floors connected by Central Stairwell (N-108/N-201) and External Fire Escape (N-206). "
            "Floor 1 features Main Lobby Exit (N-101, South), Emergency Exit East (N-107), and Loading Bay Exit (N-109, West). "
            "Floor 2 features Engineering Office (N-203), Operations Control (N-204), and External Fire Escape Stairwell (N-206, East). "
            "All structural interior walls are 60-minute fire-rated drywall, and stairwell doors are 90-minute self-closing fire doors."
        ),
    },
]


def seed_emergency_knowledge_base() -> None:
    """Populates ChromaDB with comprehensive emergency and disaster knowledge documents."""
    texts = [d["text"] for d in EMERGENCY_KNOWLEDGE_DOCUMENTS]
    metadatas = [{"category": d["category"], "title": d["title"]} for d in EMERGENCY_KNOWLEDGE_DOCUMENTS]
    try:
        vector_store.add_documents(texts=texts, metadatas=metadatas)
        logger.success("Seeded {} emergency response knowledge documents into RAG store.", len(texts))
    except Exception as exc:
        logger.error("Failed to seed emergency knowledge: {}", exc)


if __name__ == "__main__":
    seed_emergency_knowledge_base()
