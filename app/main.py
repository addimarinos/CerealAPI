from fastapi import FastAPI

from app.api.routes.cereals import router as cereals_router

app = FastAPI(title="Cereal API")

app.include_router(cereals_router)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


