from fastapi import FastAPI

from app.api.router import router
from app.errors import install_error_handling

app = FastAPI(
    title="SofraPlan API",
    description="Backend API for SofraPlan.",
    version="0.1.0",
)

install_error_handling(app)

app.include_router(router)
