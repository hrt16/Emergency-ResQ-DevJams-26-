"""
Dynamic Graph Routing Engine for VyapaarAI / EmergencyResQ.

Maintains a 2D/3D topological building network using NetworkX. Dynamically updates
edge traversal weights in real-time based on live hazard detections (fire, heavy smoke,
structural collapse) and computes mathematically optimal, hazard-evading evacuation routes
using Dijkstra's shortest path algorithm.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import networkx as nx

from utils.logger import get_logger

logger = get_logger(__name__)

# Constants for edge cost scaling
BLOCKED_PENALTY = 100_000.0  # Equivalent to infinite resistance / inaccessible
SMOKE_PENALTY_MULTIPLIER = 5.0
HAZMAT_PROXIMITY_PENALTY = 20.0


@dataclass
class NodeMetadata:
    id: str
    floor: int
    name: str
    type: str
    x: float
    y: float
    z: float
    is_exit: bool
    hazmat: dict[str, Any] | None = None
    capacity: int = 20


@dataclass
class HazardState:
    node_id: str
    has_fire: bool = False
    has_smoke: bool = False
    has_collapse: bool = False
    human_count: int = 0
    confidence: float = 0.0
    timestamp: str = ""


@dataclass
class EvacuationRoute:
    start_node: str
    start_name: str
    destination_node: str
    destination_name: str
    path: list[str]
    path_names: list[str]
    total_distance_m: float
    accumulated_risk_cost: float
    is_safe: bool
    navigational_steps: list[str]
    hazards_avoided: list[str]


class DynamicGraphRouter:
    """Deterministic Dijkstra Graph Engine with real-time hazard weighting."""

    def __init__(
        self,
        nodes_path: str | Path | None = None,
        edges_path: str | Path | None = None,
    ):
        base_dir = Path(__file__).resolve().parent.parent / "data"
        self.nodes_path = Path(nodes_path) if nodes_path else base_dir / "nodes.json"
        self.edges_path = Path(edges_path) if edges_path else base_dir / "edges.json"

        self.graph = nx.Graph()
        self.nodes_meta: dict[str, NodeMetadata] = {}
        self.active_hazards: dict[str, HazardState] = {}
        self.exit_nodes: set[str] = set()

        self._load_graph()

    def _load_graph(self) -> None:
        """Loads static floor plan topography from JSON files."""
        if not self.nodes_path.exists() or not self.edges_path.exists():
            logger.warning("Graph data files missing at {} or {}", self.nodes_path, self.edges_path)
            return

        with open(self.nodes_path, "r", encoding="utf-8") as f:
            nodes_data = json.load(f)

        for n in nodes_data.get("nodes", []):
            node_id = n["id"]
            meta = NodeMetadata(
                id=node_id,
                floor=n.get("floor", 1),
                name=n.get("name", node_id),
                type=n.get("type", "room"),
                x=float(n.get("x", 0.0)),
                y=float(n.get("y", 0.0)),
                z=float(n.get("z", 0.0)),
                is_exit=bool(n.get("is_exit", False)),
                hazmat=n.get("hazmat"),
                capacity=int(n.get("capacity", 20)),
            )
            self.nodes_meta[node_id] = meta
            self.graph.add_node(
                node_id,
                name=meta.name,
                floor=meta.floor,
                x=meta.x,
                y=meta.y,
                z=meta.z,
                is_exit=meta.is_exit,
                hazmat=meta.hazmat,
            )
            if meta.is_exit:
                self.exit_nodes.add(node_id)

        with open(self.edges_path, "r", encoding="utf-8") as f:
            edges_data = json.load(f)

        for e in edges_data.get("edges", []):
            u = e["source"]
            v = e["target"]
            dist = float(e.get("distance_m", 10.0))
            self.graph.add_edge(
                u,
                v,
                distance_m=dist,
                base_weight=dist,
                current_weight=dist,
                edge_type=e.get("type", "corridor"),
                accessibility=e.get("accessibility", "open"),
                door_type=e.get("door_type", "standard"),
            )

        logger.info(
            "Dynamic graph loaded with {} nodes ({} exits) and {} edges",
            self.graph.number_of_nodes(),
            len(self.exit_nodes),
            self.graph.number_of_edges(),
        )

    def update_node_hazard(
        self,
        node_id: str,
        has_fire: bool = False,
        has_smoke: bool = False,
        has_collapse: bool = False,
        human_count: int = 0,
        confidence: float = 1.0,
    ) -> None:
        """
        Updates the hazard state for a specific floor coordinate node and
        recomputes edge weights across the network.
        """
        if node_id not in self.nodes_meta:
            logger.warning("Node {} not found in building graph", node_id)
            return

        if not (has_fire or has_smoke or has_collapse or human_count > 0):
            self.active_hazards.pop(node_id, None)
        else:
            self.active_hazards[node_id] = HazardState(
                node_id=node_id,
                has_fire=has_fire,
                has_smoke=has_smoke,
                has_collapse=has_collapse,
                human_count=human_count,
                confidence=confidence,
            )

        self._recalculate_edge_weights()

    def clear_all_hazards(self) -> None:
        """Resets all hazards and restores default edge distances."""
        self.active_hazards.clear()
        self._recalculate_edge_weights()

    def _recalculate_edge_weights(self) -> None:
        """
        Dynamically adjusts edge weights based on active fire, smoke, and
        proximity to hazardous materials.
        """
        for u, v, data in self.graph.edges(data=True):
            base_dist = data.get("base_weight", 10.0)
            u_hazard = self.active_hazards.get(u)
            v_hazard = self.active_hazards.get(v)

            # Check for direct fire or structural collapse (edge is impassable)
            if (u_hazard and (u_hazard.has_fire or u_hazard.has_collapse)) or (
                v_hazard and (v_hazard.has_fire or v_hazard.has_collapse)
            ):
                data["current_weight"] = BLOCKED_PENALTY
                continue

            # Check for smoke degradation
            smoke_factor = 1.0
            if u_hazard and u_hazard.has_smoke:
                smoke_factor += SMOKE_PENALTY_MULTIPLIER
            if v_hazard and v_hazard.has_smoke:
                smoke_factor += SMOKE_PENALTY_MULTIPLIER

            # Check for HazMat proximity risk
            hazmat_factor = 1.0
            u_hazmat = self.nodes_meta[u].hazmat
            v_hazmat = self.nodes_meta[v].hazmat
            if (u_hazmat or v_hazmat) and any(h.has_fire or h.has_smoke for h in self.active_hazards.values()):
                hazmat_factor += HAZMAT_PROXIMITY_PENALTY

            data["current_weight"] = base_dist * smoke_factor * hazmat_factor

    def find_safest_evacuation_path(self, start_node: str) -> EvacuationRoute | None:
        """
        Executes Dijkstra's algorithm from `start_node` to all viable emergency exits,
        selecting the exit with the lowest accumulated hazard-weighted cost.
        """
        if start_node not in self.graph:
            logger.error("Start node {} does not exist in graph", start_node)
            return None

        best_exit = None
        best_path = None
        best_cost = float("inf")

        for exit_node in self.exit_nodes:
            if exit_node == start_node:
                return EvacuationRoute(
                    start_node=start_node,
                    start_name=self.nodes_meta[start_node].name,
                    destination_node=start_node,
                    destination_name=self.nodes_meta[start_node].name,
                    path=[start_node],
                    path_names=[self.nodes_meta[start_node].name],
                    total_distance_m=0.0,
                    accumulated_risk_cost=0.0,
                    is_safe=True,
                    navigational_steps=["You are already at a designated emergency exit."],
                    hazards_avoided=[],
                )

            try:
                cost = nx.dijkstra_path_length(self.graph, start_node, exit_node, weight="current_weight")
                if cost < best_cost:
                    best_cost = cost
                    best_exit = exit_node
                    best_path = nx.dijkstra_path(self.graph, start_node, exit_node, weight="current_weight")
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue

        if not best_path or best_cost >= BLOCKED_PENALTY:
            logger.warning("No safe egress route found from {} - all exits blocked!", start_node)
            # Find closest safe shelter room
            return self._fallback_shelter_route(start_node)

        # Calculate actual physical distance and synthesize step-by-step directions
        total_dist = 0.0
        for i in range(len(best_path) - 1):
            u, v = best_path[i], best_path[i + 1]
            total_dist += self.graph[u][v].get("distance_m", 0.0)

        path_names = [self.nodes_meta[n].name for n in best_path]
        steps = self._generate_turn_by_turn(best_path)
        hazards_avoided = [
            f"{self.nodes_meta[nid].name} (Fire/Smoke detected)"
            for nid in self.active_hazards
            if nid not in best_path
        ]

        return EvacuationRoute(
            start_node=start_node,
            start_name=self.nodes_meta[start_node].name,
            destination_node=best_exit,
            destination_name=self.nodes_meta[best_exit].name,
            path=best_path,
            path_names=path_names,
            total_distance_m=round(total_dist, 1),
            accumulated_risk_cost=round(best_cost, 2),
            is_safe=best_cost < BLOCKED_PENALTY,
            navigational_steps=steps,
            hazards_avoided=hazards_avoided,
        )

    def _fallback_shelter_route(self, start_node: str) -> EvacuationRoute:
        """When all exits are cutoff, route to the safest non-hazardous enclosed room."""
        safe_nodes = [
            nid for nid, meta in self.nodes_meta.items()
            if nid not in self.active_hazards and not meta.is_exit and meta.type == "room"
        ]

        best_shelter = None
        best_path = None
        min_cost = float("inf")

        for s_node in safe_nodes:
            try:
                cost = nx.dijkstra_path_length(self.graph, start_node, s_node, weight="current_weight")
                if cost < min_cost:
                    min_cost = cost
                    best_shelter = s_node
                    best_path = nx.dijkstra_path(self.graph, start_node, s_node, weight="current_weight")
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue

        if not best_path:
            return EvacuationRoute(
                start_node=start_node,
                start_name=self.nodes_meta[start_node].name,
                destination_node=start_node,
                destination_name=self.nodes_meta[start_node].name,
                path=[start_node],
                path_names=[self.nodes_meta[start_node].name],
                total_distance_m=0.0,
                accumulated_risk_cost=BLOCKED_PENALTY,
                is_safe=False,
                navigational_steps=[
                    "CRITICAL: All exit paths are engulfed by hazard.",
                    "SHELTER IN PLACE: Seal doors, place wet cloth under seams, and signal responders.",
                ],
                hazards_avoided=[],
            )

        path_names = [self.nodes_meta[n].name for n in best_path]
        return EvacuationRoute(
            start_node=start_node,
            start_name=self.nodes_meta[start_node].name,
            destination_node=best_shelter,
            destination_name=self.nodes_meta[best_shelter].name,
            path=best_path,
            path_names=path_names,
            total_distance_m=0.0,
            accumulated_risk_cost=min_cost,
            is_safe=False,
            navigational_steps=[
                f"SHELTER DIRECTIVE: Move to safe refuge area {self.nodes_meta[best_shelter].name}.",
                "Seal doors to prevent smoke infiltration and await emergency rescue team.",
            ],
            hazards_avoided=[],
        )

    def _generate_turn_by_turn(self, path: list[str]) -> list[str]:
        """Creates concise, clear tactical navigation directions along path nodes."""
        if len(path) <= 1:
            return ["Remain at current location."]

        steps = []
        for i in range(len(path) - 1):
            curr_id, next_id = path[i], path[i + 1]
            curr_meta = self.nodes_meta[curr_id]
            next_meta = self.nodes_meta[next_id]
            edge_data = self.graph[curr_id][next_id]
            dist = edge_data.get("distance_m", 10.0)

            if next_meta.is_exit:
                steps.append(
                    f"Step {i+1}: Proceed {dist:.0f}m from {curr_meta.name} directly to {next_meta.name} [EMERGENCY EXIT]."
                )
            elif next_meta.floor != curr_meta.floor:
                steps.append(
                    f"Step {i+1}: Take {next_meta.name} to Floor {next_meta.floor} ({dist:.0f}m)."
                )
            else:
                steps.append(
                    f"Step {i+1}: Move {dist:.0f}m from {curr_meta.name} into {next_meta.name}."
                )

        return steps

    def get_topology_state(self) -> dict[str, Any]:
        """Returns serializable graph snapshot for UI visualization & LLM prompt."""
        nodes_list = []
        for nid, meta in self.nodes_meta.items():
            hazard = self.active_hazards.get(nid)
            nodes_list.append({
                "id": nid,
                "floor": meta.floor,
                "name": meta.name,
                "type": meta.type,
                "x": meta.x,
                "y": meta.y,
                "z": meta.z,
                "is_exit": meta.is_exit,
                "hazmat": meta.hazmat,
                "hazard": {
                    "has_fire": hazard.has_fire if hazard else False,
                    "has_smoke": hazard.has_smoke if hazard else False,
                    "has_collapse": hazard.has_collapse if hazard else False,
                    "human_count": hazard.human_count if hazard else 0,
                } if hazard else None,
            })

        edges_list = []
        for u, v, data in self.graph.edges(data=True):
            edges_list.append({
                "source": u,
                "target": v,
                "distance_m": data.get("distance_m", 0.0),
                "current_weight": data.get("current_weight", 0.0),
                "is_blocked": data.get("current_weight", 0.0) >= BLOCKED_PENALTY,
            })

        return {
            "node_count": len(nodes_list),
            "edge_count": len(edges_list),
            "active_hazards_count": len(self.active_hazards),
            "nodes": nodes_list,
            "edges": edges_list,
        }


# Global singleton instance for easy import
graph_router = DynamicGraphRouter()
