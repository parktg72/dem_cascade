from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api import routes_db, routes_extract, routes_analysis, routes_report

app = FastAPI(title="Cascade of Care", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_db.router, prefix="/api/db")
app.include_router(routes_extract.router, prefix="/api/extract")
app.include_router(routes_analysis.router, prefix="/api/analysis")
app.include_router(routes_report.router, prefix="/api/report")


@app.get("/api/health")
def health():
    return {"status": "ok"}
