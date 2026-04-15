from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import routes_db, routes_extract, routes_analysis, routes_report
from backend.config import ensure_data_dirs, validate_runtime_config


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_runtime_config()
    ensure_data_dirs()
    yield


app = FastAPI(title="Cascade of Care", version="0.1.0", lifespan=lifespan)

# Electron loads the bundled frontend via file://; browsers send
# `Origin: null` for that scheme, so we whitelist "null" explicitly.
# Dev uses Vite on 5173.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "null",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(routes_db.router, prefix="/api/db")
app.include_router(routes_extract.router, prefix="/api/extract")
app.include_router(routes_analysis.router, prefix="/api/analysis")
app.include_router(routes_report.router, prefix="/api/report")


@app.get("/api/health")
def health():
    return {"status": "ok"}
