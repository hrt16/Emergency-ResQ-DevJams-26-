# VyapaarAI / EmergencyResQ: Edge AI Disaster Response & Emergency Routing Platform

An **offline-first, local-fog emergency intelligence and tactical evacuation system** engineered for zero-cloud resilience during disasters (fires, earthquakes, structural hazards, toxic leaks). 

The platform connects **Mobile Edge Sensor Nodes (smartphones)** running on-device computer vision and speech recognition with a **Local Fog Server** executing deterministic Dijkstra graph rerouting, ChromaDB RAG retrieval, and Local Small Language Models (SLMs via Ollama) to compute safe escape paths and synthesize incident briefings for rescue teams.

---

## 1. System Architecture

```
                                  MOBILE EDGE NODES (Smartphones)
                             ┌──────────────────────────────────────┐
                             │  CameraX Stream (30 FPS)             │
                             │       │                              │
                             │       ▼                              │
                             │  YOLOv8n / v11n TFLite (On-Device)   │
                             │  Classes: [human, fire, smoke]       │
                             │       │                              │
                             │  Microphone + STT                    │
                             │  (Cash/Nakad Rule Validator)         │
                             │       │                              │
                             │  IMU / Gyroscope / Floor Node Tracker│
                             └──────────────────┬───────────────────┘
                                                │ WebSocket Telemetry (Every 500ms)
                                                ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│                              LOCAL FOG SERVER (Laptop / Edge Node)                        │
│                                                                                           │
│  FastAPI Ingestion Gateway (/ws/mobile)                                                   │
│       │                                                                                   │
│       ├─────────────────────────────────────────┐                                         │
│       ▼                                         ▼                                         │
│  Dynamic Floor Graph (NetworkX)           Multimodal Fusion Engine                        │
│  - nodes.json (Rooms, Exits, HazMat)      - Combines Vision, Sensors, Audio               │
│  - edges.json (Corridors, Doors)          - Risk Scoring & Anomaly Gate                   │
│       │                                         │                                         │
│       ▼                                         ▼                                         │
│  Deterministic Dijkstra Router            RAG Knowledge Base (ChromaDB)                   │
│  - Fire at Node ➔ Edge Cost = ∞           - NFPA 101 Life Safety Code                     │
│  - Smoke Obscuration Penalty Multiplier   - NFPA 72 Fire Alarm Standards                  │
│  - Multi-Exit Optimization                - HazMat Containment Protocols (Rooms 103, 106) │
│  - Shelter-in-Place Fallback Directives         │                                         │
│       │                                         │                                         │
│       └────────────────────┬────────────────────┘                                         │
│                            ▼                                                              │
│                   Tactical Prompt Builder                                                 │
│                            │                                                              │
│                            ▼                                                              │
│                 Local SLM via Ollama (llama3.2 / phi3:mini / gemma3)                      │
│                            │                                                              │
│                            ▼                                                              │
│                 Structured JSON Validator & Tactical Rescue Brief                         │
└────────────────────────────┬──────────────────────────────────────────────────────────────┘
                             │ Live Broadcast (/ws/dashboard)
                             ▼
                 OPERATOR INCIDENT DASHBOARD (React + TypeScript)
```

---

## 2. Core Modules & Innovations

### A. Mobile Edge Sensor Node (`PROJECT/Hydra`)
* **On-Device YOLO Vision:** Runs quantized INT8/FP16 `.tflite` model directly on mobile NPU/GPU via CameraX. Detects:
  - `human` (Class 0): Trapped victims requiring immediate extraction.
  - `fire` (Class 1): Active combustion flames.
  - `smoke` (Class 2): Dense smoke accumulation / optical obscuration.
* **The Cash-Rule Logic:** In store/merchant transaction monitoring modes, the system inspects spoken audio.
  - If a transaction takes place, the user MUST explicitly dictate `"cash"` or `"nakad"` (e.g., *"Aaj 300 rupaye cash mila"*).
  - If the audio transcript lacks explicit cash confirmation, the system triggers an interactive UI dialog: **"Was this transaction received in Cash or UPI?"**.
* **500ms WebSocket Telemetry:** Streams real-time frames containing device ID, floor coordinate node ID, detected bounding boxes, IMU motion, and audio transaction states.

### B. Deterministic Dijkstra Routing Engine (`PROJECT/backend/routing`)
* **Dynamic Building Graph:** Encodes 2D/3D topology in `nodes.json` (coordinates, exits, HazMat specs) and `edges.json` (corridors, distances, accessibility).
* **Live Hazard Edge Scaling:**
  - When YOLO detects fire at a node (e.g. Corridor `N-102`), all connecting edge weights dynamically increase to `BLOCKED_PENALTY` ($100,000$).
  - Smoke detection applies a $5\times$ penalty multiplier to prevent sending fleeing occupants through toxic smoke.
  - Proximity to HazMat areas (Room 103 UPS batteries or Room 106 flammable solvents) triggers danger buffer zones.
* **Safe Egress & Shelter-in-Place:** Computes the mathematically shortest, safest path to clear exits. If all exits are blocked, calculates the optimal route to a secure room with a **Shelter-in-Place** directive.

### C. Ollama RAG & Tactical Risk Assessor (`PROJECT/backend/rag`)
* **Vector Store Knowledge (ChromaDB):** Loaded with NFPA 101/72 codes, building blueprint details, and specialized HazMat chemical protocols:
  - *Room 103 (UPS Batteries):* Class C electrical + Lithium-ion. Direct high-pressure water prohibited (HF gas risk). Use dry chemical / CO2.
  - *Room 106 (Chemical Storage):* Class 3 flammable solvents. Full SCBA turnout gear required.
* **Local SLM Tactical Briefing:** Integrates live Dijkstra path results, trapped victim counts, and HazMat alerts with Ollama (`llama3.2` / `phi3` / `gemma3`) to produce structured natural language orders for first responders.

### D. YOLO Training & Quantization Pipeline (`PROJECT/backend/vision`)
* **`train_yolo.py`:** Automates fine-tuning YOLOv8n / YOLOv11n on D-Fire / FLAME Roboflow datasets.
* **`export_yolo.py`:** Converts checkpoints into quantized `.tflite` with embedded Non-Maximum Suppression (NMS) and `.onnx` formats, with automated latency benchmarking.

---

## 3. Project Structure

```text
PROJECT/
├── Hydra/                          # Android Kotlin / Jetpack Compose Edge App
│   ├── app/src/main/
│   │   ├── AndroidManifest.xml     # Camera, Audio, Network permissions
│   │   └── java/com/example/hydra/
│   │       ├── MainActivity.kt     # App entrypoint & lifecycle wiring
│   │       ├── models/             # TelemetryFrame & BoundingBox contracts
│   │       ├── vision/             # YoloDetector (TFLite runtime + NMS)
│   │       ├── audio/              # CashLogicManager (Cash/Nakad rule logic)
│   │       ├── network/            # TelemetryWebSocketClient (500ms stream)
│   │       └── ui/                 # CameraDetectionScreen & Cash modal
│   └── build.gradle.kts
│
├── backend/                        # Python Edge AI Fog Server
│   ├── main.py                     # FastAPI server entrypoint
│   ├── config/settings.py          # Centralized configuration (pure edge mode)
│   ├── data/
│   │   ├── nodes.json              # Building floor plan topology & HazMat zones
│   │   └── edges.json              # Corridor distances & physical accessibility
│   ├── routing/
│   │   └── graph_router.py         # NetworkX Dynamic Dijkstra Router
│   ├── vision/
│   │   ├── train_yolo.py           # Multi-class YOLO fine-tuning pipeline
│   │   └── export_yolo.py          # TFLite INT8/FP16 & ONNX quantization exporter
│   ├── rag/
│   │   ├── vector_store.py         # ChromaDB wrapper with in-memory fallback
│   │   ├── emergency_knowledge.py  # NFPA codes & HazMat response documents
│   │   └── tactical_assessor.py    # Ollama RAG First Responder Brief generator
│   ├── fusion/fusion_engine.py     # Multimodal risk scoring (Env + Human + Motion)
│   ├── services/
│   │   ├── pipeline.py             # Core event reasoning loop
│   │   ├── mobile_gateway.py       # Ingests live mobile frames (/ws/mobile)
│   │   └── api_routes.py           # REST endpoints for topology & routing
│   ├── tools/
│   │   └── simulate_mobile_node.py # Cross-platform mobile telemetry simulator
│   └── tests/                      # Full pytest test suite (27 unit tests)
│
└── frontend/                       # Operator Incident Command Dashboard
    ├── src/                        # React + TypeScript UI
    └── package.json
```

---

## 4. Quickstart Guide

### Prerequisites
1. **Python 3.11+** installed.
2. **Node.js 18+** (for operator dashboard).
3. **Ollama** installed locally: [https://ollama.com](https://ollama.com)
   ```bash
   ollama pull gemma3:4b
   # or: ollama pull llama3.2
   ollama serve
   ```

---

### Step 1: Launch the Backend Fog Server

```powershell
cd backend

# Create virtual environment & activate
py -3.11 -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start backend server on port 8000
python main.py
```
*The server initializes SQLite, seeds the ChromaDB knowledge base, and opens `/ws/mobile` and `/ws/dashboard` WebSocket channels.*

---

### Step 2: Launch the Android Mobile App

You can run the mobile edge node using either CLI or Android Studio:

#### Method A: Direct Command Line (ADB)
1. Connect your phone via USB with **USB Debugging** enabled.
2. Run:
   ```powershell
   cd Hydra
   .\gradlew.bat installDebug
   adb shell am start -n com.example.hydra/.MainActivity
   ```

#### Method B: Android Studio GUI
1. Open Android Studio and select `PROJECT/Hydra`.
2. Select your device and click the green **Run (▶)** button.
3. Grant Camera and Audio permissions when prompted.
4. Tap **Stream 500ms** to stream live edge detections to the laptop.

---

### Step 3: Zero-Phone Terminal Simulation (Optional)

To test all edge detections without needing a physical phone connected:

```powershell
cd backend
.\.venv\Scripts\activate

# Scenario 1: Fire outbreak with dynamic rerouting
python tools\simulate_mobile_node.py --scenario fire_evacuation --count 15

# Scenario 2: Cash-Rule verification with interactive confirmation
python tools\simulate_mobile_node.py --scenario cash_prompt_rule --count 6
```

---

### Step 4: Launch Incident Command Dashboard

```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser to observe real-time incident feeds, active hazards, and Dijkstra evacuation paths.

---

## 5. API Reference

### WebSockets

| Protocol | Path | Direction | Description |
| :--- | :--- | :--- | :--- |
| `WS` | `/ws/mobile` | Mobile ➔ Backend | Ingestion of 500ms telemetry frames (YOLO boxes, node ID, audio) |
| `WS` | `/ws/dashboard` | Backend ➔ UI | Real-time fanout of routing plans, hazard alerts, and LLM briefs |

### REST Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/routing/graph` | Returns full floor plan nodes, edges, and active hazard states |
| `GET` | `/routing/evacuate/{node_id}` | Computes safest Dijkstra evacuation route from specified node |
| `POST` | `/routing/hazards` | Dynamically injects or updates a hazard at a specific node |
| `DELETE`| `/routing/hazards` | Clears all active hazards and resets edge weights |
| `GET` | `/routing/tactical-brief/{node_id}` | Generates a complete tactical rescue brief for the node |
| `GET` | `/incidents` | Retrieves logged incident audit history |
| `GET` | `/health` | System and server status check |

---

## 6. Running Automated Tests

Run the complete test suite:

```powershell
cd backend
.\.venv\Scripts\activate
pytest tests/ -v
```

**Unit Test Coverage (27 tests):**
* `test_graph_router.py`: Graph loading, Dijkstra shortest path, fire edge blocking, smoke penalty rerouting.
* `test_cash_rule.py`: Spoken "cash"/"nakad" confirmation vs. interactive UPI/Cash prompt trigger.
* `test_tactical_assessor.py`: Ollama RAG rescue brief generation & HazMat caution alerts.
* `test_fusion_engine.py`: Multimodal sensor & vision risk scoring.
* `test_decision_engine.py`: Threshold alerting logic.
* `test_llm_validation.py`: JSON extraction, schema validation, and retry logic.
