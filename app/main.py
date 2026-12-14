from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes.cereals import router as cereals_router
from app.api.routes.auth import router as auth_router


app = FastAPI(title="Cereal API")


app.include_router(cereals_router)
app.include_router(auth_router)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
