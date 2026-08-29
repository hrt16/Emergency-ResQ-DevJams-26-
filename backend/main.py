"""
Application entrypoint for the Edge AI Safety Intelligence Backend.

Wires together the mobile WebSocket gateway, RAG knowledge base, dynamic Dijkstra router,
and the orchestration pipeline, exposing a FastAPI app with a `/ws/mobile` WebSocket endpoint,
`/ws/dashboard` broadcast stream, and REST endpoints for tactical evacuation routing and health.

Run with:
    uvicorn main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from database.session import init_db
from rag.seed_documents import seed_knowledge_base
from services.api_routes import register_dashboard_ws_route, register_mobile_ws_route, router as api_router
from services.mobile_gateway import MobileWebSocketGateway
from services.pipeline import SafetyPipeline
from utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting {} (env={})", settings.app_name, settings.app_env)

    # --- Database ---
    await init_db()

    # --- RAG knowledge base ---
    try:
        seed_knowledge_base()
    except Exception as exc:  # noqa: BLE001
        logger.warning("RAG seeding skipped/failed (will retry on first query): {}", exc)

    # --- Orchestration pipeline ---
    pipeline = SafetyPipeline()
    await pipeline.start()

    # --- WebSocket Hub & Gateway (feeds the pipeline's mobile queue) ---
    from services.websocket_hub import websocket_hub
    websocket_hub.payload_queue = pipeline.mobile_queue
    mobile_gateway = MobileWebSocketGateway(payload_queue=pipeline.mobile_queue)

    # Expose shared components on app.state for route handlers
    app.state.pipeline = pipeline
    app.state.mobile_gateway = mobile_gateway
    app.state.websocket_hub = websocket_hub

    logger.success("VyapaarAI / EmergencyResQ Fog Backend is up and running in pure Mobile Edge AI mode.")

    yield

    # --- Shutdown ---
    logger.info("Shutting down...")
    await pipeline.stop()
    logger.info("Shutdown complete.")



def create_app() -> FastAPI:
    app = FastAPI(
        title="Edge AI Safety Intelligence Backend",
        description=(
            "Offline edge disaster response platform fusing mobile AI vision/sensor data, "
            "reasoning via dynamic Dijkstra routing and local SLM with RAG-grounded knowledge."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    register_mobile_ws_route(app, settings.mobile_ws_path)
    register_dashboard_ws_route(app)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=False)
