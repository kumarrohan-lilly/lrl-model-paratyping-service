from fastapi import FastAPI
from app import system
from app import model_handler

app = FastAPI(
    title="Lilly Gateway Model",
    description="Lilly Custom ML Model",
    openapi_url="/docs/v1/openapi.json"
)
app.include_router(system.router)
app.include_router(model_handler.router)
