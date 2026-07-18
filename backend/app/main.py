from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .database import CRM
from .routers import clients, deals, tasks, reports

app = FastAPI(title="Mini-CRM", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.crm = CRM(db_path="data/crm.db")

app.include_router(clients.router)
app.include_router(deals.router)
app.include_router(tasks.router)
app.include_router(reports.router)


@app.get("/health")
def health():
    return {"status": "ok"}


FRONTEND_DIR = Path("/app/frontend") if Path("/app/frontend").exists() else Path("../frontend")
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")

    @app.get("/")
    def index():
        return FileResponse(FRONTEND_DIR / "index.html")
