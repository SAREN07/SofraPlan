from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.errors import install_error_handling

app = FastAPI(
    title="SofraPlan API",
    description="Backend API for SofraPlan.",
    version="0.1.0",
)

install_error_handling(app)

app.include_router(router)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)