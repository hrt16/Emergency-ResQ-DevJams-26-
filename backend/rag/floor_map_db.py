"""
Floor Map Graph & Vector Database for EmergencyResQ.

Combines topological NetworkX floor graph structures with ChromaDB spatial vector embeddings
to support contextual RAG retrieval of room functions, HazMat ratings, stairwell locations,
and corridor connectivity.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
from rag.vector_store import vector_store
from utils.logger import get_logger

logger = get_logger(__name__)


class FloorMapDatabase:
    """Manages floor layout graph topology and semantic spatial embeddings."""

    def __init__(self, data_dir: str | Path | None = None):
        base_dir = Path(data_dir) if data_dir else Path(__file__).resolve().parent.parent / "data"
        self.nodes_file = base_dir / "nodes.json"
        self.edges_file = base_dir / "edges.json"

        self.graph = nx.Graph()
        self.nodes_data: dict[str, dict[str, Any]] = {}
        self.edges_data: list[dict[str, Any]] = []

        self._load_topology()
        self._seed_vector_database()

    def _load_topology(self) -> None:
        """Loads nodes and edges into NetworkX graph."""
        if not self.nodes_file.exists() or not self.edges_file.exists():
            logger.warning("Floor map files not found at {} / {}", self.nodes_file, self.edges_file)
            return

        with open(self.nodes_file, "r", encoding="utf-8") as f:
            raw_nodes = json.load(f).get("nodes", [])

        for n in raw_nodes:
            node_id = n["id"]
            self.nodes_data[node_id] = n
            self.graph.add_node(
                node_id,
                name=n.get("name", node_id),
                floor=n.get("floor", 1),
                type=n.get("type", "room"),
                x=n.get("x", 0.0),
                y=n.get("y", 0.0),
                z=n.get("z", 0.0),
                is_exit=n.get("is_exit", False),
                hazmat=n.get("hazmat"),
                capacity=n.get("capacity", 20),
            )

        with open(self.edges_file, "r", encoding="utf-8") as f:
            self.edges_data = json.load(f).get("edges", [])

        for e in self.edges_data:
            u = e["source"]
            v = e["target"]
            dist = float(e.get("distance_m", 10.0))
            self.graph.add_edge(
                u,
                v,
                distance_m=dist,
                weight=dist,
                type=e.get("type", "corridor"),
                accessibility=e.get("accessibility", "open"),
            )

        logger.info(
            "FloorMapDatabase initialized with {} nodes and {} edges",
            self.graph.number_of_nodes(),
            self.graph.number_of_edges(),
        )

    def _seed_vector_database(self) -> None:
        """Indexes spatial descriptions and HazMat details into ChromaDB."""
        docs: list[dict[str, Any]] = []

        for node_id, n in self.nodes_data.items():
            connected = list(self.graph.neighbors(node_id)) if node_id in self.graph else []
            hazmat_str = ""
            if n.get("hazmat"):
                hz = n["hazmat"]
                hazmat_str = f" HAZMAT ALERT: {hz.get('class', '')} - {hz.get('description', '')}."

            exit_str = " (DESIGNATED EMERGENCY EVACUATION EXIT)" if n.get("is_exit") else ""

            text = (
                f"Floor {n.get('floor', 1)} Zone {node_id}: {n.get('name', '')}. "
                f"Type: {n.get('type', 'room')}{exit_str}. "
                f"Connected to adjacent zones: {', '.join(connected)}.{hazmat_str}"
            )

            docs.append(
                {
                    "id": f"spatial_node_{node_id}",
                    "text": text,
                    "metadata": {
                        "category": "floor_plan_spatial",
                        "node_id": node_id,
                        "floor": n.get("floor", 1),
                        "is_exit": n.get("is_exit", False),
                        "type": n.get("type", "room"),
                    },
                }
            )

        if docs:
            vector_store.upsert_documents(docs)
            logger.info("Indexed {} spatial floor map nodes into ChromaDB", len(docs))

    def get_node_info(self, node_id: str) -> dict[str, Any] | None:
        return self.nodes_data.get(node_id)

    def get_all_exits(self) -> list[dict[str, Any]]:
        return [n for n in self.nodes_data.values() if n.get("is_exit")]

    def get_hazmat_zones(self) -> list[dict[str, Any]]:
        return [n for n in self.nodes_data.values() if n.get("hazmat")]

    def query_floor_context(self, query: str, active_node_id: str = "", top_k: int = 3) -> list[dict[str, Any]]:
        """Queries ChromaDB for relevant building floor spatial and HazMat context."""
        full_query = f"{query} {active_node_id}".strip()
        try:
            return vector_store.query(query_text=full_query, top_k=top_k)
        except Exception as exc:
            logger.warning("ChromaDB spatial query failed: {}", exc)
            return []


# Global singleton instance
floor_map_db = FloorMapDatabase()
