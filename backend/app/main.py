from fastapi import FastAPI

from app.api.router import router

app = FastAPI(
    title="SofraPlan API",
    description="Backend API for SofraPlan.",
    version="0.1.0",
)

app.include_router(router)