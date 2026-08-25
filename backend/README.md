# VyapaarAI / EmergencyResQ — Edge AI Fog Backend

The backend engine for the **VyapaarAI / EmergencyResQ** platform: an offline-first, local-fog disaster response and emergency routing server written in Python (FastAPI).

It ingests 500ms AI inference frames from **Mobile Edge Nodes (Smartphones)** over WebSockets, maintains a **Dynamic 2D/3D Dijkstra Graph Engine** (`nodes.json`, `edges.json`), retrieves fire safety and HazMat protocols using **ChromaDB RAG**, and generates tactical incident briefings for first responders using local Small Language Models (**Ollama**).

---

## 1. Architecture

```text
Mobile App (WebSocket /ws/mobile) ──┐
                                    ├─▶ Dynamic Graph Router (NetworkX Dijkstra)
Telemetry Frames (Every 500ms)    ──┘   - Reroutes around active Fire / Smoke
                                        │
                                        ▼
                              Multimodal Fusion Engine
                                        │
                                        ▼
                              Event Detector Gate
                                        │
                                        ▼
                              RAG Knowledge Base (ChromaDB)
                              - NFPA 101 & NFPA 72 Codes
                              - HazMat Containment Protocols
                                        │
                                        ▼
                              Tactical Prompt Builder
                                        │
                                        ▼
                              Local SLM (Ollama / Gemma / Llama 3.2)
                                        │
                                        ▼
                              Tactical Rescue Brief & SQLite Logger
                                        │
                                        ▼
                              Dashboard Broadcaster (/ws/dashboard)
```

---

## 2. Directory Layout

```text
backend/
├── main.py                     # FastAPI application entrypoint & lifespan
├── config/settings.py          # Centralized configuration (Pure Edge AI mode)
├── data/
│   ├── nodes.json              # Building floor plan topology & HazMat zones
│   └── edges.json              # Corridor distances & physical accessibility
├── routing/
│   └── graph_router.py         # Deterministic Dijkstra router with live hazard weighting
├── vision/
│   ├── train_yolo.py           # Multi-class YOLOv8/v11 fine-tuning script
│   └── export_yolo.py          # TFLite INT8/FP16 & ONNX quantization exporter
├── rag/
│   ├── vector_store.py         # ChromaDB wrapper with in-memory fallback
│   ├── embeddings.py           # Dense vector embedding wrapper with offline fallback
│   ├── emergency_knowledge.py  # Seed NFPA and HazMat knowledge base
│   └── tactical_assessor.py    # Synthesizes routes + RAG + SLM into rescue briefs
├── fusion/fusion_engine.py     # Multimodal sensor fusion (Env + Human + Motion)
├── memory/memory_store.py      # Rolling short-term memory & trends
├── prompts/prompt_builder.py   # Structured prompt assembly
├── llm/
│   ├── ollama_client.py        # Async client for local Ollama models
│   └── response_validator.py   # JSON extraction & schema validation
├── models/                     # Pydantic schemas for data contracts
├── database/                   # SQLAlchemy async engine & incident repository
├── realtime/broadcaster.py     # Live event fan-out for operator dashboard
├── tools/
│   └── simulate_mobile_node.py # Mobile telemetry simulator
├── tests/                      # 27 unit tests (pytest)
└── requirements.txt
```

---

## 3. Setup & Running

### Prerequisites
1. **Python 3.11+**
2. **Ollama** running locally: [https://ollama.com](https://ollama.com)
   ```bash
   ollama pull gemma3:4b
   ollama serve
   ```

### Installation
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Starting the Server
```powershell
python main.py
```
*Runs on `http://0.0.0.0:8000` by default.*

---

## 4. Key Endpoints

| Type | Route | Description |
| :--- | :--- | :--- |
| `WS` | `/ws/mobile` | Mobile app telemetry ingestion (500ms interval) |
| `WS` | `/ws/dashboard` | Read-only live broadcast channel for frontend dashboard |
| `GET` | `/routing/graph` | Returns building floor topography and active hazards |
| `GET` | `/routing/evacuate/{node_id}` | Calculates dynamic Dijkstra evacuation route from node |
| `POST` | `/routing/hazards` | Dynamically updates a node's hazard condition (fire/smoke/victims) |
| `DELETE` | `/routing/hazards` | Clears all hazards and resets edge weights |
| `GET` | `/routing/tactical-brief/{node_id}` | Generates full tactical rescue brief for the location |
| `GET` | `/incidents` | Lists logged incident audit history |
| `GET` | `/health` | Backend status check |
| `GET` | `/docs` | Interactive OpenAPI / Swagger UI |

---

## 5. Mobile Simulator & Testing

### Running Tests
```powershell
pytest tests/ -v
```

### Running the Live Simulator
```powershell
# Fire outbreak scenario with automatic evacuation rerouting
python tools\simulate_mobile_node.py --scenario fire_evacuation --count 15

# Cash-Rule scenario testing interactive UPI/Cash confirmation prompt
python tools\simulate_mobile_node.py --scenario cash_prompt_rule --count 6
```
