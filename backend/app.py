"""FastAPI entrypoint. Start with: uvicorn app:app --host 0.0.0.0 --port 8000."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.router import api_router
from core.lifecycle import application_lifespan


def create_app(*, initialize_resources=True, start_worker=True):
    application = FastAPI(
        lifespan=application_lifespan(initialize_resources, start_worker)
    )
    application.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
    )
    application.include_router(api_router)
    application.include_router(api_router, prefix="/api")
    return application


app = create_app()
