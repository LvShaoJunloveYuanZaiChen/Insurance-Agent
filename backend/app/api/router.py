from fastapi import APIRouter

from app.api.routes import cases, document_pipeline, graph, health, mcp_tools, reports, upload

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(cases.router)
api_router.include_router(upload.router)
api_router.include_router(graph.router)
api_router.include_router(reports.router)
api_router.include_router(document_pipeline.router)
api_router.include_router(mcp_tools.router)
